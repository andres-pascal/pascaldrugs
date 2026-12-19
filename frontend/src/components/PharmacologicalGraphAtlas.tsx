"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowLeft,
  ArrowUpRight,
  Compass,
  GitBranch,
  Layers,
  Loader2,
  Network,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { getPharmacologicalGraphAtlas } from "@/lib/api";
import type {
  GraphAtlasCommunity,
  GraphAtlasResponse,
  GraphBridgeDrugItem,
} from "@/lib/types";

const ATC1_COLORS: Record<string, { fill: string; stroke: string; badge: string }> = {
  N: { fill: "#6366f1", stroke: "#3730a3", badge: "bg-indigo-100 text-indigo-950 ring-indigo-300" },
  L: { fill: "#9333ea", stroke: "#581c87", badge: "bg-purple-100 text-purple-950 ring-purple-300" },
  A: { fill: "#d97706", stroke: "#78350f", badge: "bg-amber-100 text-amber-950 ring-amber-300" },
  J: { fill: "#059669", stroke: "#065f46", badge: "bg-emerald-100 text-emerald-950 ring-emerald-300" },
  C: { fill: "#e11d48", stroke: "#881337", badge: "bg-rose-100 text-rose-950 ring-rose-300" },
  R: { fill: "#0284c7", stroke: "#075985", badge: "bg-sky-100 text-sky-950 ring-sky-300" },
  G: { fill: "#db2777", stroke: "#831843", badge: "bg-pink-100 text-pink-950 ring-pink-300" },
  M: { fill: "#ea580c", stroke: "#7c2d12", badge: "bg-orange-100 text-orange-950 ring-orange-300" },
  B: { fill: "#dc2626", stroke: "#7f1d1d", badge: "bg-red-100 text-red-950 ring-red-300" },
  D: { fill: "#0d9488", stroke: "#115e59", badge: "bg-teal-100 text-teal-950 ring-teal-300" },
  H: { fill: "#2563eb", stroke: "#1e3a8a", badge: "bg-blue-100 text-blue-950 ring-blue-300" },
  P: { fill: "#16a34a", stroke: "#14532d", badge: "bg-green-100 text-green-950 ring-green-300" },
  S: { fill: "#0891b2", stroke: "#164e63", badge: "bg-cyan-100 text-cyan-950 ring-cyan-300" },
  V: { fill: "#475569", stroke: "#1e293b", badge: "bg-slate-100 text-slate-800 ring-slate-300" },
};

type ExplorerTab = "bridges" | "communities" | "siblings" | "audit";
type BridgeSortKey = "bridge_score" | "participation_coeff" | "betweenness_norm" | "ddi_degree" | "guidelines_bridged_count";

export function PharmacologicalGraphAtlas() {
  const [atlas, setAtlas] = useState<GraphAtlasResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<ExplorerTab>("bridges");
  const [searchQuery, setSearchQuery] = useState("");
  const [atcFilter, setAtcFilter] = useState<string>("ALL");
  const [bridgeSort, setBridgeSort] = useState<BridgeSortKey>("bridge_score");

  const [selectedCommunityId, setSelectedCommunityId] = useState<string | null>(null);
  const [selectedBridgeInn, setSelectedBridgeInn] = useState<string | null>("warfarin");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    getPharmacologicalGraphAtlas(controller.signal)
      .then((data) => {
        setAtlas(data);
        setError(null);
        if (data.top_bridge_drugs.length > 0) {
          setSelectedBridgeInn(data.top_bridge_drugs[0].inn_en);
          setSelectedCommunityId(null);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : "No se pudo cargar el Atlas del Grafo.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, []);

  // Deterministic radial SVG coordinates: Outer ring = Top 24 Communities, Inner ring = Top 12 Specialty Bridges
  const svgGeometry = useMemo(() => {
    if (!atlas) return null;
    const cx = 380;
    const cy = 240;
    const outerRx = 305;
    const outerRy = 185;
    const innerRx = 148;
    const innerRy = 94;

    const commList = atlas.communities.slice(0, 24);
    const commNodes = commList.map((c, idx) => {
      const angle = (2 * Math.PI * idx) / commList.length - Math.PI / 2;
      const x = cx + outerRx * Math.cos(angle);
      const y = cy + outerRy * Math.sin(angle);
      const r = Math.max(13, Math.min(25, 7 + Math.sqrt(c.member_count) * 1.9));
      const color = ATC1_COLORS[c.primary_atc1] || ATC1_COLORS.V;
      return { comm: c, x, y, r, color };
    });

    const commPosById = new Map(commNodes.map((n) => [n.comm.community_id, n]));

    const bridgeList = atlas.top_bridge_drugs.slice(0, 12);
    const bridgeNodes = bridgeList.map((b, idx) => {
      const angle = (2 * Math.PI * idx) / bridgeList.length - Math.PI / 2;
      const x = cx + innerRx * Math.cos(angle);
      const y = cy + innerRy * Math.sin(angle);
      const r = Math.max(10, Math.min(18, 8 + (b.bridge_score / 100) * 9));
      const bridgedIds = b.communities_bridged_labels_es
        .map((lbl) => lbl.split(" · ")[0]?.trim())
        .filter((cid) => commPosById.has(cid));
      return { bridge: b, x, y, r, bridgedIds };
    });

    return { cx, cy, commNodes, bridgeNodes, commPosById };
  }, [atlas]);

  const selectedCommunity: GraphAtlasCommunity | null = useMemo(() => {
    if (!atlas || !selectedCommunityId) return null;
    return atlas.communities.find((c) => c.community_id === selectedCommunityId) || null;
  }, [atlas, selectedCommunityId]);

  const selectedBridge: GraphBridgeDrugItem | null = useMemo(() => {
    if (!atlas || !selectedBridgeInn) return null;
    return atlas.top_bridge_drugs.find((b) => b.inn_en === selectedBridgeInn) || null;
  }, [atlas, selectedBridgeInn]);

  const filteredBridges = useMemo(() => {
    if (!atlas) return [];
    const q = searchQuery.trim().toLowerCase();
    return [...atlas.top_bridge_drugs]
      .filter((b) => {
        if (!q) return true;
        return (
          b.inn_es.toLowerCase().includes(q) ||
          b.inn_en.toLowerCase().includes(q) ||
          b.home_community_label_es.toLowerCase().includes(q) ||
          b.communities_bridged_labels_es.some((l) => l.toLowerCase().includes(q))
        );
      })
      .sort((a, b) => (b[bridgeSort] as number) - (a[bridgeSort] as number));
  }, [atlas, searchQuery, bridgeSort]);

  const filteredCommunities = useMemo(() => {
    if (!atlas) return [];
    const q = searchQuery.trim().toLowerCase();
    return atlas.communities.filter((c) => {
      if (atcFilter !== "ALL" && c.primary_atc1 !== atcFilter && !c.atc1_codes.includes(atcFilter)) {
        return false;
      }
      if (!q) return true;
      return (
        c.label_es.toLowerCase().includes(q) ||
        c.community_id.toLowerCase().includes(q) ||
        c.top_hubs_es.some((h) => h.toLowerCase().includes(q)) ||
        c.members_sample.some((m) => m.inn_es.toLowerCase().includes(q) || m.inn_en.toLowerCase().includes(q))
      );
    });
  }, [atlas, searchQuery, atcFilter]);

  const filteredSiblings = useMemo(() => {
    if (!atlas) return [];
    const q = searchQuery.trim().toLowerCase();
    if (!q) return atlas.cross_atc_siblings;
    return atlas.cross_atc_siblings.filter(
      (s) =>
        s.drug_a_es.toLowerCase().includes(q) ||
        s.drug_b_es.toLowerCase().includes(q) ||
        s.atc4_a.toLowerCase().includes(q) ||
        s.atc4_b.toLowerCase().includes(q),
    );
  }, [atlas, searchQuery]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Navigation Strip */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-800 transition hover:border-teal-400 hover:bg-teal-50"
            >
              <ArrowLeft className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              Volver a Concomitant Pascal
            </Link>
            <div className="hidden items-center gap-1.5 text-sm font-extrabold text-slate-900 sm:flex">
              <Network className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Atlas del Grafo Farmacológico Multicapa
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-50 px-3 py-1 text-[11px] font-bold text-teal-950 ring-1 ring-teal-200">
            <ShieldCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            100 % Bibliográfico · 0 % PHI · No-SaMD
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
        {/* Hero Banner */}
        <section className="rounded-3xl bg-gradient-to-br from-teal-950 via-slate-900 to-indigo-950 p-6 text-white shadow-md">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-3xl space-y-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-[11px] font-bold text-teal-200 ring-1 ring-white/15">
                <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                Teoría de Grafos aplicada al Cubo de Conocimiento de Pascal
              </span>
              <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">
                Familias Terapéuticas, Fármacos Puente y Equivalencia Estructural
              </h1>
              <p className="text-xs leading-relaxed text-slate-200 sm:text-sm">
                Modelamos el vademécum como una red multicapa (ATC + Interacciones DDI + Guías Clínicas + CYP450/PGx + FDC).
                La modularidad revela comunidades funcionales reales, los <strong>Fármacos Puente</strong> identifican
                medicamentos que conectan múltiples especialidades (intermediación de Brandes + coeficiente de participación P),
                y la equivalencia estructural impulsa el <strong>Motor de Sustitutos de Menor Cruce</strong>.
              </p>
            </div>
            {atlas && (
              <div className="grid shrink-0 grid-cols-2 gap-2.5 sm:grid-cols-4 lg:grid-cols-2">
                <div className="rounded-2xl bg-white/10 px-3.5 py-2.5 ring-1 ring-white/15">
                  <div className="text-[10px] font-semibold uppercase tracking-wide text-teal-200">Modularidad Q</div>
                  <div className="font-mono-code text-xl font-extrabold text-white">{atlas.modularity_q.toFixed(3)}</div>
                  <div className="text-[10px] text-slate-300">{atlas.communities_count} comunidades</div>
                </div>
                <div className="rounded-2xl bg-white/10 px-3.5 py-2.5 ring-1 ring-white/15">
                  <div className="text-[10px] font-semibold uppercase tracking-wide text-teal-200">Nodos / DDI</div>
                  <div className="font-mono-code text-xl font-extrabold text-white">{atlas.total_inns}</div>
                  <div className="text-[10px] text-slate-300">{atlas.ddi_edges} aristas DDI</div>
                </div>
                <div className="rounded-2xl bg-white/10 px-3.5 py-2.5 ring-1 ring-white/15">
                  <div className="text-[10px] font-semibold uppercase tracking-wide text-teal-200">Comp. Gigante</div>
                  <div className="font-mono-code text-xl font-extrabold text-emerald-300">{atlas.giant_component_pct}%</div>
                  <div className="text-[10px] text-slate-300">{atlas.giant_component_nodes} nodos DDI</div>
                </div>
                <div className="rounded-2xl bg-white/10 px-3.5 py-2.5 ring-1 ring-white/15">
                  <div className="text-[10px] font-semibold uppercase tracking-wide text-teal-200">Cobertura Red</div>
                  <div className="font-mono-code text-xl font-extrabold text-amber-300">
                    {atlas.coverage_audit.connected_clinical_pct}%
                  </div>
                  <div className="text-[10px] text-slate-300">{atlas.coverage_audit.isolated_count} periféricos</div>
                </div>
              </div>
            )}
          </div>
        </section>

        {loading && (
          <div className="flex items-center justify-center gap-2 rounded-2xl border border-slate-200 bg-white p-12 text-sm font-semibold text-slate-600">
            <Loader2 className="h-5 w-5 animate-spin text-teal-700" aria-hidden="true" />
            Calculando comunidades, intermediación de Brandes y participación cross-especialidad…
          </div>
        )}

        {error && (
          <div className="rounded-2xl border border-rose-300 bg-rose-50 p-4 text-xs font-semibold text-rose-900">
            {error}
          </div>
        )}

        {atlas && svgGeometry && (
          <>
            {/* Interactive Multilayer SVG Constellation + Inspector */}
            <section className="grid gap-4 lg:grid-cols-12">
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs lg:col-span-8">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-sm font-extrabold text-slate-900">
                      Constelación Interactiva: Comunidades Terapéuticas (anillo exterior) y Fármacos Puente (centro)
                    </h2>
                    <p className="text-[11px] text-slate-600">
                      Toca cualquier <strong>Fármaco Puente</strong> central o cualquier <strong>Comunidad (C01–C24)</strong> para resaltar las conexiones entre especialidades.
                    </p>
                  </div>
                </div>

                <div className="overflow-x-auto rounded-xl border border-slate-100 bg-slate-950 p-2">
                  <svg
                    viewBox="0 0 760 480"
                    className="mx-auto h-auto w-full min-w-[540px]"
                    role="img"
                    aria-label="Mapa interactivo de comunidades terapéuticas y fármacos puente del cubo Pascal"
                  >
                    {/* Subtle orbital rings */}
                    <ellipse
                      cx={svgGeometry.cx}
                      cy={svgGeometry.cy}
                      rx={305}
                      ry={185}
                      fill="none"
                      stroke="#1e293b"
                      strokeWidth="1"
                      strokeDasharray="4 4"
                    />
                    <ellipse
                      cx={svgGeometry.cx}
                      cy={svgGeometry.cy}
                      rx={148}
                      ry={94}
                      fill="none"
                      stroke="#134e4a"
                      strokeWidth="1"
                      strokeDasharray="3 3"
                    />

                    {/* Cross-specialty chords from inner Bridge Drugs to outer Communities */}
                    {svgGeometry.bridgeNodes.map(({ bridge, x, y, bridgedIds }) => {
                      const isBridgeActive = selectedBridgeInn === bridge.inn_en;
                      return bridgedIds.map((cid) => {
                        const target = svgGeometry.commPosById.get(cid);
                        if (!target) return null;
                        const isCommActive = selectedCommunityId === cid;
                        const highlighted = isBridgeActive || isCommActive;
                        const mx = (x + target.x) / 2 + (svgGeometry.cx - (x + target.x) / 2) * 0.18;
                        const my = (y + target.y) / 2 + (svgGeometry.cy - (y + target.y) / 2) * 0.18;
                        return (
                          <path
                            key={`chord-${bridge.inn_en}-${cid}`}
                            d={`M ${x} ${y} Q ${mx} ${my} ${target.x} ${target.y}`}
                            fill="none"
                            stroke={highlighted ? "#2dd4bf" : "#334155"}
                            strokeWidth={highlighted ? 2.1 : 0.6}
                            strokeOpacity={highlighted ? 0.9 : 0.28}
                          />
                        );
                      });
                    })}

                    {/* Outer Ring: 24 Therapeutic Communities */}
                    {svgGeometry.commNodes.map(({ comm, x, y, r, color }) => {
                      const isSelected = selectedCommunityId === comm.community_id;
                      const isBridgedBySelected = Boolean(
                        selectedBridge &&
                          selectedBridge.communities_bridged_labels_es.some((l) =>
                            l.startsWith(`${comm.community_id} ·`),
                          ),
                      );
                      return (
                        <g
                          key={comm.community_id}
                          onClick={() => {
                            setSelectedCommunityId(comm.community_id);
                            setSelectedBridgeInn(null);
                          }}
                          className="cursor-pointer"
                        >
                          <circle
                            cx={x}
                            cy={y}
                            r={isSelected ? r + 3 : r}
                            fill={color.fill}
                            fillOpacity={isSelected || isBridgedBySelected ? 0.96 : 0.72}
                            stroke={isSelected || isBridgedBySelected ? "#f8fafc" : color.stroke}
                            strokeWidth={isSelected || isBridgedBySelected ? 2.4 : 1.2}
                          />
                          <text
                            x={x}
                            y={y + 3.5}
                            textAnchor="middle"
                            fontSize="9.5"
                            fontWeight="800"
                            fill="#ffffff"
                          >
                            {comm.community_id}
                          </text>
                          <title>
                            {`${comm.community_id} · ${comm.label_es} (${comm.member_count} fármacos)`}
                          </title>
                        </g>
                      );
                    })}

                    {/* Inner Ring: Top 12 Specialty Bridge Drugs */}
                    {svgGeometry.bridgeNodes.map(({ bridge, x, y, r }) => {
                      const isSelected = selectedBridgeInn === bridge.inn_en;
                      const shortName = bridge.inn_es.split(" (")[0].slice(0, 11);
                      return (
                        <g
                          key={bridge.inn_en}
                          onClick={() => {
                            setSelectedBridgeInn(bridge.inn_en);
                            setSelectedCommunityId(null);
                          }}
                          className="cursor-pointer"
                        >
                          <circle
                            cx={x}
                            cy={y}
                            r={isSelected ? r + 3 : r}
                            fill={isSelected ? "#f59e0b" : "#14b8a6"}
                            stroke={isSelected ? "#fef3c7" : "#042f2e"}
                            strokeWidth={isSelected ? 2.8 : 1.5}
                          />
                          <text
                            x={x}
                            y={y + r + 11}
                            textAnchor="middle"
                            fontSize="9"
                            fontWeight="700"
                            fill={isSelected ? "#fde68a" : "#ccfbf1"}
                          >
                            {shortName}
                          </text>
                          <title>
                            {`${bridge.inn_es} · Score ${bridge.bridge_score} · P=${bridge.participation_coeff} · ${bridge.communities_bridged_count} comunidades`}
                          </title>
                        </g>
                      );
                    })}

                    {/* Center label */}
                    <text x={svgGeometry.cx} y={svgGeometry.cy - 4} textAnchor="middle" fontSize="10" fontWeight="800" fill="#5eead4">
                      PUENTES
                    </text>
                    <text x={svgGeometry.cx} y={svgGeometry.cy + 9} textAnchor="middle" fontSize="8.5" fontWeight="600" fill="#94a3b8">
                      Q = {atlas.modularity_q.toFixed(3)}
                    </text>
                  </svg>
                </div>
              </div>

              {/* Right-hand Live Inspector Card */}
              <aside className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs lg:col-span-4">
                {selectedBridge ? (
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                          <GitBranch className="h-3 w-3" aria-hidden="true" />
                          Fármaco Puente · Score {selectedBridge.bridge_score}
                        </span>
                        <h3 className="mt-1.5 text-lg font-extrabold text-slate-900">
                          {selectedBridge.inn_es}
                        </h3>
                        <p className="text-[11px] font-semibold text-slate-600">
                          Comunidad origen: {selectedBridge.home_community_id} · {selectedBridge.home_community_label_es}
                        </p>
                      </div>
                      <span className="rounded-lg bg-slate-100 px-2 py-1 font-mono-code text-[11px] font-bold text-slate-700">
                        {selectedBridge.atc_code}
                      </span>
                    </div>

                    <p className="rounded-xl bg-teal-50/70 p-2.5 text-xs leading-relaxed text-teal-950 ring-1 ring-teal-200">
                      {selectedBridge.bridge_role_es}
                    </p>

                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">
                        <div className="text-[10px] font-semibold text-slate-500">Participación P</div>
                        <div className="font-mono-code text-sm font-extrabold text-teal-900">
                          {selectedBridge.participation_coeff.toFixed(2)}
                        </div>
                      </div>
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">
                        <div className="text-[10px] font-semibold text-slate-500">Brandes</div>
                        <div className="font-mono-code text-sm font-extrabold text-indigo-900">
                          {selectedBridge.betweenness_norm.toFixed(2)}
                        </div>
                      </div>
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">
                        <div className="text-[10px] font-semibold text-slate-500">Grado DDI</div>
                        <div className="font-mono-code text-sm font-extrabold text-rose-800">
                          {selectedBridge.ddi_degree}
                        </div>
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <div className="text-[11px] font-bold text-slate-700">
                        Principales comunidades que conecta ({selectedBridge.communities_bridged_count}):
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {selectedBridge.communities_bridged_labels_es.map((lbl) => (
                          <button
                            key={lbl}
                            type="button"
                            onClick={() => {
                              const cid = lbl.split(" · ")[0];
                              setSelectedCommunityId(cid);
                              setSelectedBridgeInn(null);
                            }}
                            className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-left text-[10.5px] font-semibold text-slate-800 hover:border-teal-400 hover:bg-teal-50"
                          >
                            {lbl}
                          </button>
                        ))}
                      </div>
                    </div>

                    {selectedBridge.guidelines_bridged_es.length > 0 && (
                      <div className="space-y-1">
                        <div className="text-[11px] font-bold text-slate-700">Guías clínicas vinculadas:</div>
                        <ul className="space-y-0.5 text-[11px] text-slate-600">
                          {selectedBridge.guidelines_bridged_es.map((g) => (
                            <li key={g}>• {g}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    <Link
                      href={`/?meds=${encodeURIComponent(selectedBridge.inn_es.split(" (")[0])}`}
                      className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-3 py-2 text-xs font-bold text-white transition hover:bg-teal-900"
                    >
                      Probar {selectedBridge.inn_es.split(" (")[0]} en Pascal
                      <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                  </div>
                ) : selectedCommunity ? (
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span
                          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[10px] font-extrabold ring-1 ${
                            (ATC1_COLORS[selectedCommunity.primary_atc1] || ATC1_COLORS.V).badge
                          }`}
                        >
                          {selectedCommunity.community_id} · ATC {selectedCommunity.atc1_codes.join("/")}
                        </span>
                        <h3 className="mt-1.5 text-base font-extrabold text-slate-900">
                          {selectedCommunity.label_es}
                        </h3>
                      </div>
                      <span className="rounded-lg bg-slate-100 px-2 py-1 text-xs font-extrabold text-slate-800">
                        {selectedCommunity.member_count} INNs
                      </span>
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-center text-[11px]">
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">
                        <div className="text-[10px] text-slate-500">Aristas internas</div>
                        <div className="font-mono-code font-extrabold text-slate-900">
                          {selectedCommunity.internal_ddi_edges}
                        </div>
                      </div>
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">
                        <div className="text-[10px] text-slate-500">Puentes externos</div>
                        <div className="font-mono-code font-extrabold text-teal-800">
                          {selectedCommunity.external_bridge_edges}
                        </div>
                      </div>
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">
                        <div className="text-[10px] text-slate-500">Grado medio</div>
                        <div className="font-mono-code font-extrabold text-indigo-800">
                          {selectedCommunity.avg_ddi_degree}
                        </div>
                      </div>
                    </div>

                    <div className="space-y-1">
                      <div className="text-[11px] font-bold text-slate-700">
                        Miembros destacados (ordenados por conectividad DDI):
                      </div>
                      <div className="flex max-h-48 flex-wrap gap-1 overflow-y-auto pr-1">
                        {selectedCommunity.members_sample.slice(0, 24).map((m) => (
                          <Link
                            key={m.inn_en}
                            href={`/?meds=${encodeURIComponent(m.inn_es.split(" (")[0])}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-0.5 text-[10.5px] font-semibold text-slate-800 hover:border-teal-400 hover:bg-teal-50"
                          >
                            <span>{m.inn_es.split(" (")[0]}</span>
                            <span className="font-mono-code text-[9.5px] text-slate-500">
                              {m.ddi_degree}
                            </span>
                          </Link>
                        ))}
                      </div>
                    </div>

                    {selectedCommunity.top_guidelines_es.length > 0 && (
                      <div className="space-y-0.5 text-[11px] text-slate-600">
                        <div className="font-bold text-slate-700">Guías clínicas base:</div>
                        {selectedCommunity.top_guidelines_es.map((g) => (
                          <div key={g}>• {g}</div>
                        ))}
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-slate-600">
                    Toca cualquier nodo del grafo para inspeccionar sus métricas.
                  </p>
                )}
              </aside>
            </section>

            {/* Explorer Tabs + Search */}
            <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                <div className="flex flex-wrap gap-1.5" role="tablist">
                  {(
                    [
                      { id: "bridges", label: `Fármacos Puente (${atlas.top_bridge_drugs.length})`, Icon: GitBranch },
                      { id: "communities", label: `Comunidades (${atlas.communities_count})`, Icon: Layers },
                      { id: "siblings", label: `Hermanos Cross-ATC (${atlas.cross_atc_siblings.length})`, Icon: Compass },
                      { id: "audit", label: "Auditoría y Brechas", Icon: Activity },
                    ] as const
                  ).map(({ id, label, Icon }) => (
                    <button
                      key={id}
                      type="button"
                      role="tab"
                      aria-selected={activeTab === id}
                      onClick={() => setActiveTab(id)}
                      className={`inline-flex min-h-[36px] items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                        activeTab === id
                          ? "bg-teal-800 text-white shadow-2xs"
                          : "border border-slate-200 bg-slate-50 text-slate-700 hover:border-teal-300 hover:bg-teal-50"
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      {label}
                    </button>
                  ))}
                </div>

                {activeTab !== "audit" && (
                  <div className="relative w-full sm:w-64">
                    <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                    <input
                      type="search"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Buscar fármaco, comunidad o ATC…"
                      className="w-full rounded-xl border border-slate-300 bg-white py-1.5 pr-3 pl-8 text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
                    />
                  </div>
                )}
              </div>

              {/* TAB 1: Specialty Bridge Drugs */}
              {activeTab === "bridges" && (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
                    <p>
                      Medicamentos que actúan como <strong>conectores entre especialidades</strong>: combinan alta participación cross-comunidad (P), intermediación de Brandes y presencia en múltiples guías.
                    </p>
                    <label className="inline-flex items-center gap-1.5 font-semibold text-slate-700">
                      Ordenar por:
                      <select
                        value={bridgeSort}
                        onChange={(e) => setBridgeSort(e.target.value as BridgeSortKey)}
                        className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-bold text-slate-900"
                      >
                        <option value="bridge_score">Índice Puente global</option>
                        <option value="participation_coeff">Participación cross-especialidad (P)</option>
                        <option value="betweenness_norm">Intermediación (Brandes)</option>
                        <option value="ddi_degree">Grado DDI</option>
                        <option value="guidelines_bridged_count">Guías clínicas conectadas</option>
                      </select>
                    </label>
                  </div>

                  <div className="grid gap-2.5 md:grid-cols-2">
                    {filteredBridges.map((b) => (
                      <div
                        key={b.inn_en}
                        onClick={() => {
                          setSelectedBridgeInn(b.inn_en);
                          setSelectedCommunityId(null);
                        }}
                        className={`cursor-pointer rounded-xl border p-3 text-xs transition ${
                          selectedBridgeInn === b.inn_en
                            ? "border-teal-500 bg-teal-50/50 ring-1 ring-teal-300"
                            : "border-slate-200 bg-slate-50/50 hover:border-teal-300"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <div className="flex flex-wrap items-center gap-1.5 font-extrabold text-slate-900">
                              <span>{b.inn_es}</span>
                              <span className="rounded bg-white px-1.5 py-0.5 font-mono-code text-[10px] font-semibold text-slate-600 ring-1 ring-slate-200">
                                {b.atc_code}
                              </span>
                            </div>
                            <div className="mt-0.5 text-[11px] text-slate-600">{b.bridge_role_es}</div>
                          </div>
                          <span className="shrink-0 rounded-full bg-teal-800 px-2 py-0.5 font-mono-code text-[11px] font-extrabold text-white">
                            {b.bridge_score}
                          </span>
                        </div>
                        <div className="mt-2 flex flex-wrap items-center gap-2 text-[10.5px] font-semibold text-slate-700">
                          <span className="rounded bg-white px-1.5 py-0.5 ring-1 ring-slate-200">
                            P = {b.participation_coeff.toFixed(2)}
                          </span>
                          <span className="rounded bg-white px-1.5 py-0.5 ring-1 ring-slate-200">
                            Brandes = {b.betweenness_norm.toFixed(2)}
                          </span>
                          <span className="rounded bg-white px-1.5 py-0.5 ring-1 ring-slate-200">
                            {b.ddi_degree} DDI · {b.communities_bridged_count} áreas
                          </span>
                          {b.guidelines_bridged_count >= 2 && (
                            <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-indigo-950">
                              {b.guidelines_bridged_count} guías
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* TAB 2: Therapeutic Communities */}
              {activeTab === "communities" && (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => setAtcFilter("ALL")}
                      className={`rounded-lg px-2.5 py-1 text-[11px] font-bold ${
                        atcFilter === "ALL"
                          ? "bg-slate-900 text-white"
                          : "border border-slate-200 bg-slate-50 text-slate-700"
                      }`}
                    >
                      Todos ({atlas.communities_count})
                    </button>
                    {atlas.atc1_distribution.map((a) => (
                      <button
                        key={a.code}
                        type="button"
                        onClick={() => setAtcFilter(a.code)}
                        className={`rounded-lg px-2 py-1 text-[11px] font-bold ${
                          atcFilter === a.code
                            ? "bg-teal-800 text-white"
                            : "border border-slate-200 bg-white text-slate-700 hover:bg-teal-50"
                        }`}
                      >
                        {a.code} ({a.count})
                      </button>
                    ))}
                  </div>

                  <div className="grid gap-3 md:grid-cols-2">
                    {filteredCommunities.map((c) => {
                      const col = ATC1_COLORS[c.primary_atc1] || ATC1_COLORS.V;
                      return (
                        <div
                          key={c.community_id}
                          onClick={() => {
                            setSelectedCommunityId(c.community_id);
                            setSelectedBridgeInn(null);
                          }}
                          className="cursor-pointer space-y-2 rounded-xl border border-slate-200 bg-slate-50/50 p-3.5 text-xs transition hover:border-teal-400"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <span className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${col.badge}`}>
                                {c.community_id} · ATC {c.atc1_codes.join(" / ")}
                              </span>
                              <h3 className="mt-1 text-sm font-extrabold text-slate-900">{c.label_es}</h3>
                            </div>
                            <span className="shrink-0 rounded-lg bg-white px-2 py-0.5 font-mono-code text-xs font-extrabold text-slate-800 ring-1 ring-slate-200">
                              {c.member_count} INNs
                            </span>
                          </div>
                          <div className="flex flex-wrap gap-1">
                            {c.top_hubs_es.map((h) => (
                              <span
                                key={h}
                                className="rounded-md bg-white px-2 py-0.5 text-[10.5px] font-semibold text-slate-700 ring-1 ring-slate-200"
                              >
                                {h}
                              </span>
                            ))}
                          </div>
                          <div className="flex flex-wrap items-center justify-between gap-1 text-[10.5px] text-slate-500">
                            <span>
                              {c.medications_count} medicamentos · {c.supplements_count} suplementos · {c.external_bridge_edges} aristas puente
                            </span>
                            <Link
                              href={`/?meds=${encodeURIComponent(c.top_hubs_es.slice(0, 2).join(","))}`}
                              onClick={(e) => e.stopPropagation()}
                              className="inline-flex items-center gap-0.5 font-bold text-teal-800 hover:underline"
                            >
                              Probar muestra <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
                            </Link>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* TAB 3: Cross-ATC Structural Equivalence Siblings */}
              {activeTab === "siblings" && (
                <div className="space-y-3">
                  <p className="text-xs text-slate-600">
                    Pares de fármacos en <strong>distintas subfamilias ATC-4</strong> descubiertos automáticamente por compartir los mismos vecinos en el grafo de interacciones (índice de Jaccard ≥ 0,50 sin usar etiquetas taxonómicas).
                  </p>
                  <div className="grid gap-2.5 md:grid-cols-2">
                    {filteredSiblings.map((s) => (
                      <div
                        key={`${s.drug_a_en}-${s.drug_b_en}`}
                        className="rounded-xl border border-slate-200 bg-slate-50/50 p-3 text-xs"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="font-extrabold text-slate-900">
                            {s.drug_a_es.split(" (")[0]}{" "}
                            <span className="font-mono-code text-[10px] font-semibold text-slate-500">({s.atc4_a})</span>
                            {" ↔ "}
                            {s.drug_b_es.split(" (")[0]}{" "}
                            <span className="font-mono-code text-[10px] font-semibold text-slate-500">({s.atc4_b})</span>
                          </div>
                          <span className="shrink-0 rounded-full bg-indigo-100 px-2 py-0.5 font-mono-code text-[10.5px] font-extrabold text-indigo-950">
                            J = {s.jaccard_similarity.toFixed(2)}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-slate-600">
                          <strong>{s.shared_ddi_neighbors_count} vecinos DDI compartidos:</strong>{" "}
                          {s.shared_ddi_neighbors_sample_es.join(", ")}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* TAB 4: Topological Coverage & Peripheral Gap Audit */}
              {activeTab === "audit" && (
                <div className="space-y-4 text-xs">
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    {[
                      { label: "Capa DDI curada", val: atlas.coverage_audit.ddi_covered_inns, color: "bg-rose-600" },
                      { label: "Capa Guías Clínicas", val: atlas.coverage_audit.guideline_covered_inns, color: "bg-indigo-600" },
                      { label: "Capa Enzimas CYP/Transp.", val: atlas.coverage_audit.cyp_covered_inns, color: "bg-teal-600" },
                      { label: "Capa Farmacogenética (PGx)", val: atlas.coverage_audit.pgx_covered_inns, color: "bg-violet-600" },
                    ].map((row) => {
                      const pct = Math.round((100 * row.val) / Math.max(1, atlas.coverage_audit.total_inns));
                      return (
                        <div key={row.label} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                          <div className="font-bold text-slate-800">{row.label}</div>
                          <div className="mt-1 flex items-baseline justify-between">
                            <span className="font-mono-code text-lg font-extrabold text-slate-900">{row.val}</span>
                            <span className="font-mono-code text-xs font-bold text-slate-600">{pct}%</span>
                          </div>
                          <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-200">
                            <div className={`h-full rounded-full ${row.color}`} style={{ width: `${pct}%` }} />
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="font-extrabold text-slate-900">
                        Nodos periféricos restantes ({atlas.coverage_audit.isolated_count} de {atlas.coverage_audit.total_inns} INNs · Puerta CI Gate 9)
                      </h3>
                      <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-950">
                        {atlas.coverage_audit.connected_clinical_pct}% conectados a ≥ 1 capa clínica
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-600">
                      Estos nodos tienen 0 interacciones DDI sistémicas relevantes, sin metabolismo CYP/PGx accionable y sin vínculo a guías de alto riesgo (en su mayoría suplementos nutricionales o venotónicos benignos). Gate 9 vigila automáticamente en CI que ningún medicamento crítico quede aislado.
                    </p>
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {atlas.coverage_audit.isolated_sample.map((item) => (
                        <span
                          key={item.inn_en}
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700"
                        >
                          {item.inn_es}{" "}
                          <span className="font-mono-code text-[10px] text-slate-400">({item.atc_code || "—"})</span>
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
