"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  ArrowLeftRight,
  BookOpen,
  CheckCircle2,
  Compass,
  Copy,
  ExternalLink,
  Layers,
  Link2,
  Search,
  ShieldAlert,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { getGuidelinesCatalog } from "@/lib/api";
import {
  buildPascalClinicoReturnPayload,
  buildPascalClinicoReturnUrl,
  decodePascalDxOrdersHash,
} from "@/lib/pascalDxBridge";
import type {
  AnalyzeResponse,
  ClinicalConditionCode,
  ClinicalGuidelineRef,
  ExternalConditionAlternativeLineInput,
  RegimenOptimizeResponse,
  TreatmentLineStep,
} from "@/lib/types";

interface MbeEscalationDrawerProps {
  open: boolean;
  onClose: () => void;
  data: AnalyzeResponse;
  result: RegimenOptimizeResponse | null;
  activeExternalLines: ExternalConditionAlternativeLineInput[];
  activeConditionCodes: ClinicalConditionCode[];
  focusDrugInn?: string | null;
  pascalDxDiseaseId?: string | null;
  pascalDxDiseaseNameEs?: string | null;
  reconciledInnsEn: string[];
  onSimulateEscalationLine: (line: ExternalConditionAlternativeLineInput) => void;
  onRemoveEscalationLine: (lineId: string) => void;
  onToggleConditionCode: (code: ClinicalConditionCode) => void;
  onImportPascalDxLines: (
    lines: ExternalConditionAlternativeLineInput[],
    conditions: ClinicalConditionCode[],
    labelEs: string,
  ) => void;
}

const ALL_40_CLINICAL_CONDITIONS: Array<{
  code: ClinicalConditionCode;
  label: string;
  domain: string;
}> = [
  { code: "mechanical_heart_valve", label: "Válvula mecánica / SAF", domain: "Cardiovascular / Hemato" },
  { code: "af_nonvalvular", label: "FA no valvular", domain: "Cardiovascular / Hemato" },
  { code: "af_recent_pci", label: "FA + Stent / ICP reciente", domain: "Cardiovascular / Hemato" },
  { code: "acs_recent_dapt_lt12m", label: "SCA / DAPT <12 meses", domain: "Cardiovascular / Hemato" },
  { code: "hfref_four_pillars", label: "IC-FEr (4 pilares)", domain: "Cardiovascular / Hemato" },
  { code: "hta_resistant_ckd", label: "HTA resistente / ERC SRAA", domain: "Cardiovascular / Hemato" },
  { code: "long_qt_congenital_or_tdp", label: "QT largo congénito / TdP", domain: "Cardiovascular / Hemato" },
  { code: "vte_active_acute_lt3m", label: "TEV agudo (<3 meses)", domain: "Cardiovascular / Hemato" },
  { code: "vte_cancer_associated", label: "TEV asociado a cáncer", domain: "Cardiovascular / Hemato" },
  { code: "obstetric_vte_pregnancy", label: "Embarazo / Lactancia / HTA gest.", domain: "Obstetricia / Renal" },
  { code: "chronic_kidney_disease_g4_g5", label: "ERC G4–G5 / Diálisis", domain: "Obstetricia / Renal" },
  { code: "dka_euglycemic_sglt2i", label: "Ayuno NPO / Riesgo euCAD", domain: "Metabolismo / Endo" },
  { code: "gout_chronic_tophaceous_ckd", label: "Gota crónica / tofácea", domain: "Metabolismo / Endo" },
  { code: "thyroid_hypo_replacement", label: "Hipotiroidismo (Levotiroxina)", domain: "Metabolismo / Endo" },
  { code: "severe_osteoporosis_antiresorptive", label: "Osteoporosis grave", domain: "Metabolismo / Endo" },
  { code: "cirrhosis_ascites", label: "Cirrosis / Ascitis / PBE", domain: "Digestivo / Hepático" },
  { code: "portal_htn_variceal_prophylaxis", label: "HTA portal / Várices (BBNS)", domain: "Digestivo / Hepático" },
  { code: "esophagitis_la_cd_barrett_ugib", label: "Esofagitis C/D · Barrett · HDA", domain: "Digestivo / Hepático" },
  { code: "gerd_mild_functional", label: "ERGE leve / Gastroprotección", domain: "Digestivo / Hepático" },
  { code: "h_pylori_active_eradication", label: "Erradicación H. pylori", domain: "Digestivo / Hepático" },
  { code: "septic_shock_esbl", label: "Shock séptico / BLEE (MERINO)", domain: "Infectología" },
  { code: "hiv_art_chronic", label: "VIH (esquema TAR)", domain: "Infectología" },
  { code: "hbv_chronic_coinfection", label: "VHB / HBsAg+ (conservar TDF/TAF)", domain: "Infectología" },
  { code: "covid19_high_risk_outpatient", label: "COVID-19 alto riesgo", domain: "Infectología" },
  { code: "tuberculosis_active_rize", label: "Tuberculosis activa (RIZE)", domain: "Infectología" },
  { code: "fungal_invasive_mold_azole", label: "Micosis invasiva (azol)", domain: "Infectología" },
  { code: "mrsa_bacteremia_endocarditis", label: "SARM / Endocarditis", domain: "Infectología" },
  { code: "c_difficile_colitis", label: "Colitis por C. difficile", domain: "Infectología" },
  { code: "solid_organ_transplant_cni", label: "Trasplante (CNI / mTOR)", domain: "Trasplante / Onco / Autoinm." },
  { code: "solid_organ_transplant_mmf", label: "Trasplante / LES (MMF)", domain: "Trasplante / Onco / Autoinm." },
  { code: "oncology_fluoropyrimidine", label: "Oncología (5-FU / Capecitabina)", domain: "Trasplante / Onco / Autoinm." },
  { code: "breast_cancer_tamoxifen_cyp2d6", label: "Cáncer mama (Tamoxifeno)", domain: "Trasplante / Onco / Autoinm." },
  { code: "autoimmune_dmard_mtx", label: "Autoinmune (Metotrexato sem.)", domain: "Trasplante / Onco / Autoinm." },
  { code: "bipolar_lithium", label: "Trastorno bipolar (Litio)", domain: "Neuro / Psiquiatría" },
  { code: "epilepsy_status_or_refractory", label: "Epilepsia refractaria / Estatus", domain: "Neuro / Psiquiatría" },
  { code: "parkinson_motor_fluctuations", label: "Parkinson (Levodopa)", domain: "Neuro / Psiquiatría" },
  { code: "myasthenia_gravis", label: "Miastenia gravis", domain: "Neuro / Psiquiatría" },
  { code: "psychosis_clozapine_anchor", label: "Psicosis ancla (Clozapina)", domain: "Neuro / Psiquiatría" },
  { code: "asthma_persistent_controller", label: "Asma persistente", domain: "Respiratorio" },
  { code: "copd_exacerbation_or_severe", label: "EPOC grave / exacerbación", domain: "Respiratorio" },
];

function mapLineCodeToTier(
  lineCode: string,
): "1L" | "1L_alt" | "2L" | "enabler" | "3L" | "bridge_monitor" {
  if (lineCode === "first_line") return "1L_alt";
  if (lineCode === "third_line_special") return "3L";
  if (lineCode === "rescue_symptomatic") return "2L";
  return "2L";
}

export function MbeEscalationDrawer({
  open,
  onClose,
  data,
  result,
  activeExternalLines,
  activeConditionCodes,
  focusDrugInn = null,
  pascalDxDiseaseId = null,
  pascalDxDiseaseNameEs = null,
  reconciledInnsEn,
  onSimulateEscalationLine,
  onRemoveEscalationLine,
  onToggleConditionCode,
  onImportPascalDxLines,
}: MbeEscalationDrawerProps) {
  const [activeTab, setActiveTab] = useState<"case_lines" | "catalog_32" | "pascal_clinico">("case_lines");
  const [targetSourceInn, setTargetSourceInn] = useState<string>(focusDrugInn || "");
  const [catalogGuidelines, setCatalogGuidelines] = useState<ClinicalGuidelineRef[]>([]);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [catalogLoaded, setCatalogLoaded] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [condSearchQuery, setCondSearchQuery] = useState("");
  const [rawImportHash, setRawImportHash] = useState("");
  const [importFeedback, setImportFeedback] = useState<{ ok: boolean; text: string } | null>(null);
  const [copiedReturnJson, setCopiedReturnJson] = useState(false);

  const conflictDrugs = useMemo(() => {
    const map = new Map<string, string>();
    for (const g of result?.drug_groups || []) {
      map.set(g.drug_inn_en.toLowerCase(), g.drug_inn_es);
    }
    for (const d of data.drugs || []) {
      if (d.drug.resolved && !map.has(d.drug.inn_en.toLowerCase())) {
        map.set(d.drug.inn_en.toLowerCase(), d.drug.inn_es.split(" (")[0].trim());
      }
    }
    return Array.from(map.entries()).map(([inn, label]) => ({ inn, label }));
  }, [result, data.drugs]);

  useEffect(() => {
    if (!open) return;
    if (focusDrugInn) {
      setTargetSourceInn(focusDrugInn.toLowerCase());
    } else if (!targetSourceInn && conflictDrugs.length > 0) {
      setTargetSourceInn(conflictDrugs[0].inn);
    }
  }, [open, focusDrugInn, conflictDrugs, targetSourceInn]);

  // Lazy-load all 32 MBE guidelines once when clinician opens Tab 2
  useEffect(() => {
    if (!open || activeTab !== "catalog_32" || catalogLoaded || catalogLoading) return;
    const ctrl = new AbortController();
    setCatalogLoading(true);
    void getGuidelinesCatalog(
      data.profile_echo?.country_iso2 || "CL",
      true,
      undefined,
      ctrl.signal,
      data.lang || "es",
    )
      .then((res) => {
        setCatalogGuidelines(res.guidelines || []);
        setCatalogLoaded(true);
      })
      .catch(() => {
        // Fallback smoothly to already-loaded case guidelines
        setCatalogGuidelines(data.clinical_guidelines || []);
        setCatalogLoaded(true);
      })
      .finally(() => setCatalogLoading(false));
    return () => ctrl.abort();
  }, [open, activeTab, catalogLoaded, catalogLoading, data.profile_echo?.country_iso2, data.lang, data.clinical_guidelines]);

  const activeInnSet = useMemo(() => {
    const s = new Set<string>();
    for (const d of data.drugs || []) {
      s.add(d.drug.inn_en.toLowerCase());
      s.add(d.drug.inn_es.split(" (")[0].trim().toLowerCase());
    }
    return s;
  }, [data.drugs]);

  const filteredGuidelines = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const src = catalogGuidelines.length > 0 ? catalogGuidelines : data.clinical_guidelines || [];
    if (!q) return src;
    return src.filter((g) => {
      const hay = `${g.title_es} ${g.organization} ${g.domain_label_es} ${(g.treatment_lines || [])
        .map((tl: TreatmentLineStep) => `${tl.line_label_es} ${(tl.example_agents_es || []).join(" ")}`)
        .join(" ")}`.toLowerCase();
      return hay.includes(q);
    });
  }, [catalogGuidelines, data.clinical_guidelines, searchQuery]);

  const filteredConditions = useMemo(() => {
    const q = condSearchQuery.trim().toLowerCase();
    if (!q) return ALL_40_CLINICAL_CONDITIONS;
    return ALL_40_CLINICAL_CONDITIONS.filter(
      (c) =>
        c.label.toLowerCase().includes(q) ||
        c.domain.toLowerCase().includes(q) ||
        c.code.toLowerCase().includes(q),
    );
  }, [condSearchQuery]);

  if (!open) return null;

  const escLayer = result?.mbe_escalation_layer;
  const effectiveSourceInn = targetSourceInn || conflictDrugs[0]?.inn || "";
  const effectiveSourceLabel =
    conflictDrugs.find((d) => d.inn === effectiveSourceInn)?.label || effectiveSourceInn;

  const handleTriggerCandidateFromGuideline = (
    candInn: string,
    guidelineTitle: string,
    org: string,
    lineCode: string,
    lineLabel: string,
  ) => {
    const cleanCand = candInn.trim().toLowerCase();
    if (!cleanCand || !effectiveSourceInn) return;
    const tier = mapLineCodeToTier(lineCode);
    onSimulateEscalationLine({
      line_id: `mbe_drawer_${effectiveSourceInn}_to_${cleanCand}`.slice(0, 64),
      line_tier: tier,
      line_label_es: `${lineLabel}: valorar ${cleanCand} en lugar de ${effectiveSourceLabel}`.slice(0, 160),
      required_inns_en: [cleanCand],
      replaces_inns_en: [effectiveSourceInn],
      guideline_citation_es: `${org} · ${guidelineTitle}`.slice(0, 160),
      evidence_grade_es: `Guía MBE (${tier})`,
      is_enabler_addon: false,
      monitoring_thresholds_es: [
        "Simulada por Capa de Escalada MBE frente a todo el esquema; confirmar dosis y ficha técnica.",
      ],
    });
  };

  const handleImportHashSubmit = () => {
    const trimmed = rawImportHash.trim();
    if (!trimmed) return;
    const decoded = decodePascalDxOrdersHash(trimmed, data.profile_echo?.country_iso2 || "CL");
    if (!decoded) {
      setImportFeedback({
        ok: false,
        text: "No se reconoció un enlace válido `#pascal_dx_orders=` o `#pascal_dx=` de Pascal Clínico.",
      });
      return;
    }
    const condCodes = decoded.declaredConditions.map((c) => c.condition_id);
    if (decoded.externalConditionLines.length === 0 && condCodes.length === 0) {
      setImportFeedback({
        ok: false,
        text: "El enlace de Pascal Clínico no traía líneas alternativas v2.3 ni escenarios declarados adicionales.",
      });
      return;
    }
    onImportPascalDxLines(
      decoded.externalConditionLines,
      condCodes,
      decoded.banner.diseaseNameEs || "Pascal Clínico",
    );
    setImportFeedback({
      ok: true,
      text: `Importado de ${decoded.banner.diseaseNameEs}: ${decoded.externalConditionLines.length} línea(s) 2.ª/3.ª y ${condCodes.length} escenario(s). Re-analizando Grafo…`,
    });
    setRawImportHash("");
  };

  const selectedLineIds = activeExternalLines.map((l) => l.line_id);
  const returnUrl = buildPascalClinicoReturnUrl({
    diseaseId: pascalDxDiseaseId || "conciliacion_concomitant",
    reconciledInnsEn,
    selectedLineIds,
    unresolvedMusCount: result?.mus_dead_end_count ?? 0,
  });

  const handleCopyReturnJson = () => {
    const payload = buildPascalClinicoReturnPayload({
      diseaseId: pascalDxDiseaseId || "conciliacion_concomitant",
      reconciledInnsEn,
      selectedLineIds,
      unresolvedMusCount: result?.mus_dead_end_count ?? 0,
    });
    try {
      void navigator.clipboard?.writeText(JSON.stringify(payload, null, 2));
      setCopiedReturnJson(true);
      window.setTimeout(() => setCopiedReturnJson(false), 2200);
    } catch {
      // Ignore clipboard failure
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Capa de Escalada por Guías MBE y Pascal Clínico"
      data-testid="mbe-escalation-drawer"
      className="fixed inset-0 z-[70] flex justify-end bg-slate-950/50 backdrop-blur-[1px]"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl">
        {/* Drawer Header */}
        <div className="flex items-start justify-between gap-3 border-b border-indigo-200 bg-gradient-to-r from-indigo-950 via-indigo-900 to-teal-900 px-5 py-4 text-white">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5 text-[10.5px] font-extrabold tracking-wide text-indigo-100">
                <Compass className="h-3 w-3" />
                Capa de Escalada MBE / Pascal Clínico
              </span>
              <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-100">
                0 % PHI · No-SaMD · G1–G5
              </span>
            </div>
            <h3 className="text-base font-extrabold leading-tight">
              Explorar 2.ª–3.ª línea de Guías MBE y Puente Pascal Clínico
            </h3>
            <p className="text-[11.5px] text-indigo-100/90">
              Selecciona cualquier alternativa de siguiente peldaño: Concomitant Pascal la re-simula en vivo frente a todo el esquema (antihipertensivos, anticoagulantes, anclas y órganos).
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar panel de Guías MBE y Pascal Clínico"
            className="rounded-lg bg-white/10 p-1.5 text-white hover:bg-white/20"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Target source drug selector bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-5 py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-bold text-slate-700">Fármaco a escalar / reemplazar:</span>
            <select
              aria-label="Fármaco origen a escalar"
              value={effectiveSourceInn}
              onChange={(e) => setTargetSourceInn(e.target.value)}
              className="rounded-lg border border-indigo-300 bg-white px-2.5 py-1 text-xs font-extrabold text-indigo-950 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              {conflictDrugs.map((d) => (
                <option key={d.inn} value={d.inn}>
                  {d.label}
                </option>
              ))}
            </select>
          </div>
          {activeExternalLines.length > 0 && (
            <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[10.5px] font-extrabold text-indigo-950">
              {activeExternalLines.length} línea(s) en simulación activa
            </span>
          )}
        </div>

        {/* 3 Drawer Tabs */}
        <div className="grid grid-cols-3 border-b border-slate-200 bg-white text-[11.5px] font-extrabold">
          <button
            type="button"
            onClick={() => setActiveTab("case_lines")}
            className={`flex items-center justify-center gap-1.5 border-b-2 px-3 py-2.5 transition ${
              activeTab === "case_lines"
                ? "border-indigo-700 bg-indigo-50/60 text-indigo-950"
                : "border-transparent text-slate-600 hover:bg-slate-50"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            Líneas del caso
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("catalog_32")}
            className={`flex items-center justify-center gap-1.5 border-b-2 px-3 py-2.5 transition ${
              activeTab === "catalog_32"
                ? "border-teal-700 bg-teal-50/60 text-teal-950"
                : "border-transparent text-slate-600 hover:bg-slate-50"
            }`}
          >
            <BookOpen className="h-3.5 w-3.5" />
            32 Guías + 40 Escenarios
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("pascal_clinico")}
            className={`flex items-center justify-center gap-1.5 border-b-2 px-3 py-2.5 transition ${
              activeTab === "pascal_clinico"
                ? "border-sky-700 bg-sky-50/60 text-sky-950"
                : "border-transparent text-slate-600 hover:bg-slate-50"
            }`}
          >
            <ArrowLeftRight className="h-3.5 w-3.5" />
            Pascal Clínico (1.213)
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
          {/* TAB 1: Active Case Lines & Matched Guidelines */}
          {activeTab === "case_lines" && (
            <>
              {escLayer && (
                <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-3 text-indigo-950">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-extrabold">Estado de la Capa de Escalada MBE</span>
                    <div className="flex flex-wrap gap-1.5 text-[10.5px] font-bold">
                      <span className="rounded-full bg-indigo-900 px-2 py-0.5 text-white">
                        {escLayer.external_bridge_lines_promoted_to_graph} puente en Grafo
                      </span>
                      <span className="rounded-full bg-teal-100 px-2 py-0.5 text-teal-950">
                        {escLayer.internal_mbe_escalations_promoted} escalada(s) MBE
                      </span>
                    </div>
                  </div>
                  <p className="mt-1 text-[11px] font-medium text-indigo-900">{escLayer.headline_es}</p>
                </div>
              )}

              {/* Active injected external / MBE lines with 1-click remove */}
              {activeExternalLines.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-[11px] font-extrabold uppercase tracking-wide text-slate-500">
                    Líneas 2.ª/3.ª actualmente convocadas en esta simulación ({activeExternalLines.length})
                  </h4>
                  {activeExternalLines.map((ln) => {
                    const statusItem = escLayer?.available_escalation_items.find(
                      (i) => i.escalation_id === `esc_ext:${ln.line_id}`,
                    );
                    return (
                      <div
                        key={ln.line_id}
                        className="flex items-start justify-between gap-2 rounded-xl border border-indigo-200 bg-white p-2.5 shadow-2xs"
                      >
                        <div className="space-y-0.5">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="rounded bg-indigo-800 px-1.5 py-0.5 text-[10px] font-extrabold text-white">
                              {ln.line_tier}
                            </span>
                            <span className="font-extrabold text-slate-900">{ln.line_label_es}</span>
                          </div>
                          <div className="text-[10.5px] text-slate-600">
                            {(ln.replaces_inns_en || []).join(" + ")} → <strong>{ln.required_inns_en.join(" + ")}</strong> ·{" "}
                            {ln.guideline_citation_es}
                          </div>
                          {statusItem && (
                            <div
                              className={`text-[10.5px] font-bold ${
                                statusItem.status === "promoted_to_graph"
                                  ? "text-emerald-800"
                                  : statusItem.status === "available_in_portfolio"
                                    ? "text-teal-800"
                                    : "text-rose-700"
                              }`}
                            >
                              {statusItem.status === "promoted_to_graph"
                                ? "✓ Promovida al Grafo: "
                                : statusItem.status === "available_in_portfolio"
                                  ? "📊 Disponible en Portafolio: "
                                  : "⛔ Vetada por seguridad: "}
                              {statusItem.safety_note_es}
                            </div>
                          )}
                        </div>
                        <button
                          type="button"
                          onClick={() => onRemoveEscalationLine(ln.line_id)}
                          className="rounded-lg p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-700"
                          title="Quitar línea de esta simulación"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Matched case clinical guidelines 2L/3L */}
              <div className="space-y-2.5">
                <h4 className="text-[11px] font-extrabold uppercase tracking-wide text-slate-500">
                  Siguientes peldaños de las Guías MBE activas en este caso ({data.clinical_guidelines?.length || 0})
                </h4>
                {(data.clinical_guidelines || []).length === 0 ? (
                  <p className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-3 text-[11px] text-slate-600">
                    No se detectaron guías específicas en el resumen basal. Abre la pestaña{" "}
                    <strong>32 Guías + 40 Escenarios</strong> para buscar cualquier patología o peldaño MBE.
                  </p>
                ) : (
                  (data.clinical_guidelines || []).map((g) => {
                    const nextLines = (g.treatment_lines || []).filter((tl) => tl.line_code !== "avoid_caution");
                    return (
                      <div key={g.guideline_id} className="rounded-xl border border-slate-200 bg-white p-3 shadow-2xs">
                        <div className="flex flex-wrap items-center justify-between gap-1.5">
                          <span className="font-extrabold text-slate-900">{g.title_es}</span>
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">
                            {g.organization} ({g.evidence_year})
                          </span>
                        </div>
                        <div className="mt-2 space-y-2">
                          {nextLines.map((tl) => (
                            <div key={`${g.guideline_id}:${tl.line_code}:${tl.line_label_es}`} className="rounded-lg bg-slate-50 p-2">
                              <div className="flex flex-wrap items-center gap-1.5 text-[10.5px] font-extrabold text-indigo-950">
                                <span
                                  className={`rounded px-1.5 py-0.5 text-[9.5px] font-extrabold ${
                                    tl.line_code === "second_line"
                                      ? "bg-indigo-100 text-indigo-900"
                                      : tl.line_code === "third_line_special"
                                        ? "bg-amber-100 text-amber-950"
                                        : "bg-teal-100 text-teal-900"
                                  }`}
                                >
                                  {tl.line_code === "first_line"
                                    ? "1.ª línea"
                                    : tl.line_code === "second_line"
                                      ? "2.ª línea"
                                      : tl.line_code === "third_line_special"
                                        ? "3.ª línea / Esp."
                                        : "Rescate"}
                                </span>
                                <span>{tl.line_label_es}</span>
                              </div>
                              <p className="mt-0.5 text-[10.5px] text-slate-600">{tl.summary_es}</p>
                              <div className="mt-1.5 flex flex-wrap gap-1.5">
                                {(tl.example_agents_es || []).slice(0, 8).map((agent: string) => {
                                  const cleanAgent = agent.split("(")[0].trim();
                                  const alreadyActive = activeInnSet.has(cleanAgent.toLowerCase());
                                  return (
                                    <button
                                      key={`${g.guideline_id}:${tl.line_code}:${agent}`}
                                      type="button"
                                      disabled={alreadyActive || !effectiveSourceInn}
                                      onClick={() =>
                                        handleTriggerCandidateFromGuideline(
                                          cleanAgent,
                                          g.title_es,
                                          g.organization,
                                          tl.line_code,
                                          tl.line_label_es,
                                        )
                                      }
                                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[10.5px] font-bold transition ${
                                        alreadyActive
                                          ? "cursor-default bg-slate-200 text-slate-500"
                                          : "bg-indigo-700 text-white hover:bg-indigo-800"
                                      }`}
                                    >
                                      {alreadyActive ? "Ya activo:" : "⚡ Simular"} {cleanAgent}
                                    </button>
                                  );
                                })}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </>
          )}

          {/* TAB 2: Full 32 MBE Guidelines Catalog + All 40 Clinical Conditions */}
          {activeTab === "catalog_32" && (
            <>
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h4 className="text-[11px] font-extrabold uppercase tracking-wide text-teal-900">
                    Catálogo completo de 32 Guías MBE ({filteredGuidelines.length})
                  </h4>
                  {catalogLoading && <span className="text-[10.5px] font-semibold text-teal-700">Cargando catálogo…</span>}
                </div>
                <div className="relative">
                  <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Buscar guía o molécula (ej. Dolor OMS, HTA ESC, Gota, IC-FEr, tramadol, nebivolol)…"
                    className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-8 pr-3 text-xs focus:border-teal-600 focus:outline-none"
                  />
                </div>
                <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
                  {filteredGuidelines.map((g) => {
                    const lines23 = (g.treatment_lines || []).filter(
                      (tl: TreatmentLineStep) => tl.line_code !== "avoid_caution",
                    );
                    return (
                      <details
                        key={`cat:${g.guideline_id}`}
                        className="rounded-xl border border-slate-200 bg-white p-2.5 open:border-teal-300 open:bg-teal-50/20"
                      >
                        <summary className="flex cursor-pointer list-none items-center justify-between gap-2 font-extrabold text-slate-900">
                          <span>
                            {g.title_es}{" "}
                            <span className="font-semibold text-slate-500">
                              · {g.organization} ({g.evidence_year})
                            </span>
                          </span>
                          <span className="rounded bg-teal-100 px-1.5 py-0.5 text-[10px] font-bold text-teal-950">
                            {lines23.length} línea(s)
                          </span>
                        </summary>
                        <div className="mt-2 space-y-2 border-t border-slate-100 pt-2">
                          {lines23.map((tl: TreatmentLineStep) => (
                            <div key={`cat:${g.guideline_id}:${tl.line_code}:${tl.line_label_es}`} className="space-y-1">
                              <div className="text-[10.5px] font-extrabold text-teal-950">
                                [{tl.line_code === "first_line" ? "1L" : tl.line_code === "second_line" ? "2L" : "3L"}]{" "}
                                {tl.line_label_es}
                              </div>
                              <div className="flex flex-wrap gap-1">
                                {(tl.example_agents_es || []).slice(0, 10).map((agent: string) => {
                                  const cleanAgent = agent.split("(")[0].trim();
                                  const alreadyActive = activeInnSet.has(cleanAgent.toLowerCase());
                                  return (
                                    <button
                                      key={`catbtn:${g.guideline_id}:${tl.line_code}:${agent}`}
                                      type="button"
                                      disabled={alreadyActive || !effectiveSourceInn}
                                      onClick={() =>
                                        handleTriggerCandidateFromGuideline(
                                          cleanAgent,
                                          g.title_es,
                                          g.organization,
                                          tl.line_code,
                                          tl.line_label_es,
                                        )
                                      }
                                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold transition ${
                                        alreadyActive
                                          ? "bg-slate-200 text-slate-500"
                                          : "bg-teal-800 text-white hover:bg-teal-900"
                                      }`}
                                    >
                                      {alreadyActive ? `Activo: ${cleanAgent}` : `⚡ ${cleanAgent}`}
                                    </button>
                                  );
                                })}
                              </div>
                            </div>
                          ))}
                        </div>
                      </details>
                    );
                  })}
                </div>
              </div>

              {/* Complete 40 ClinicalConditionCode selector */}
              <div className="space-y-2 border-t border-slate-200 pt-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className="text-[11px] font-extrabold uppercase tracking-wide text-indigo-900">
                    40 Escenarios Clínicos de Alto Impacto (restricciones duras MBE · 0 % PHI)
                  </h4>
                  <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-extrabold text-indigo-950">
                    {activeConditionCodes.length} activo(s)
                  </span>
                </div>
                <input
                  type="text"
                  value={condSearchQuery}
                  onChange={(e) => setCondSearchQuery(e.target.value)}
                  placeholder="Filtrar 40 escenarios (ej. válvula, IC-FEr, embarazo, gota, tamoxifeno, BLEE)…"
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-indigo-600 focus:outline-none"
                />
                <div className="flex flex-wrap gap-1.5">
                  {filteredConditions.map((c) => {
                    const isOn = activeConditionCodes.includes(c.code);
                    return (
                      <button
                        key={c.code}
                        type="button"
                        onClick={() => onToggleConditionCode(c.code)}
                        className={`rounded-full px-2.5 py-1 text-[10.5px] font-bold transition ${
                          isOn
                            ? "bg-indigo-900 text-white shadow-2xs"
                            : "border border-slate-300 bg-white text-slate-700 hover:border-indigo-400 hover:bg-indigo-50"
                        }`}
                      >
                        {isOn ? "✓ " : "+ "}
                        {c.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            </>
          )}

          {/* TAB 3: Bidirectional Pascal Clínico Bridge (1,213 pathologies · 0% PHI) */}
          {activeTab === "pascal_clinico" && (
            <div className="space-y-4">
              <div className="rounded-xl border border-sky-200 bg-sky-50/70 p-3.5 text-sky-950">
                <div className="flex items-center gap-2 font-extrabold">
                  <Layers className="h-4 w-4 text-sky-800" />
                  Puente bidireccional con Pascal Clínico (1.213 patologías · Contrato v2.3 · 0 % PHI)
                </div>
                <p className="mt-1 text-[11px] leading-relaxed text-sky-900">
                  Cuando un callejón terapéutico exige explorar guías especializadas o líneas 2.ª/3.ª de una patología concreta, puedes abrir{" "}
                  <strong>Pascal Clínico</strong>, copiar el enlace sin datos personales (`#pascal_dx_orders=` o `#pascal_dx=`) e inyectar sus líneas alternativas aquí sin perder tus selecciones del Grafo.
                </p>
                {pascalDxDiseaseNameEs && (
                  <div className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-white px-2.5 py-1 text-[11px] font-extrabold text-sky-950 ring-1 ring-sky-200">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" />
                    Sesión enlazada con Pascal Clínico: {pascalDxDiseaseNameEs}
                  </div>
                )}
                <div className="mt-3 flex flex-wrap gap-2">
                  <a
                    href="https://clinico.drugsconcomitant.com/"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-sky-800 px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-sky-900"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    Abrir Pascal Clínico (1.213 patologías)
                  </a>
                </div>
              </div>

              {/* Hot-import mid-session without losing Graph drafts */}
              <div className="space-y-2 rounded-xl border border-slate-200 bg-white p-3.5">
                <div className="flex items-center gap-1.5 font-extrabold text-slate-900">
                  <Link2 className="h-4 w-4 text-indigo-700" />
                  Importar líneas 2.ª/3.ª en caliente (sin cerrar el Grafo)
                </div>
                <p className="text-[11px] text-slate-600">
                  Pega aquí el enlace o fragmento <code>#pascal_dx_orders=...</code> o <code>#pascal_dx=...</code> generado por Pascal Clínico.
                </p>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <input
                    type="text"
                    value={rawImportHash}
                    onChange={(e) => setRawImportHash(e.target.value)}
                    placeholder="https://drugsconcomitant.com/#pascal_dx_orders=..."
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs focus:border-indigo-600 focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={handleImportHashSubmit}
                    className="rounded-lg bg-indigo-800 px-3.5 py-1.5 text-xs font-extrabold text-white hover:bg-indigo-900"
                  >
                    ⚡ Importar y simular
                  </button>
                </div>
                {importFeedback && (
                  <div
                    className={`rounded-lg px-2.5 py-1.5 text-[11px] font-bold ${
                      importFeedback.ok
                        ? "bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200"
                        : "bg-rose-50 text-rose-900 ring-1 ring-rose-200"
                    }`}
                  >
                    {importFeedback.text}
                  </div>
                )}
              </div>

              {/* Bidirectional Return back to Pascal Clínico */}
              <div className="space-y-2 rounded-xl border border-emerald-200 bg-emerald-50/50 p-3.5">
                <div className="flex items-center gap-1.5 font-extrabold text-emerald-950">
                  <ArrowLeftRight className="h-4 w-4 text-emerald-800" />
                  Retornar esquema conciliado a Pascal Clínico (v2.3 · 0 % PHI)
                </div>
                <p className="text-[11px] text-emerald-900">
                  Devuelve únicamente códigos INN conciliados ({reconciledInnsEn.length} fármaco(s)) y líneas seleccionadas, sin ningún dato identificatorio del paciente.
                </p>
                <div className="rounded-lg bg-white/90 px-2.5 py-1.5 text-[10.5px] font-semibold text-slate-700 ring-1 ring-emerald-200">
                  <strong>Esquema conciliado:</strong> {reconciledInnsEn.join(" + ") || "Sin cambios pendientes"}
                </div>
                <div className="flex flex-wrap gap-2">
                  <a
                    href={returnUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    data-testid="pascal-clinico-return-link"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-800 px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-emerald-900"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    ↩ Devolver esquema a Pascal Clínico
                  </a>
                  <button
                    type="button"
                    onClick={handleCopyReturnJson}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-300 bg-white px-3 py-1.5 text-[11px] font-extrabold text-emerald-950 hover:bg-emerald-100"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    {copiedReturnJson ? "✓ JSON v2.3 copiado" : "Copiar contrato JSON v2.3"}
                  </button>
                </div>
              </div>

              <div className="flex items-start gap-2 rounded-lg bg-slate-50 p-2.5 text-[10.5px] text-slate-600">
                <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" />
                <span>
                  Referencia bibliográfica comparativa No-SaMD (0 % PHI). Toda línea convocada pasa obligatoriamente por las Puertas G1–G5 y simulación acoplada antes de proponerse en el Grafo.
                </span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
