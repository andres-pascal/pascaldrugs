"use client";

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  BookOpenCheck,
  CheckCircle2,
  Database,
  FileQuestion,
  Filter,
  Layers,
  Microscope,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  XCircle,
} from "lucide-react";
import {
  COMPLETE_EVIDENCE_VARIABLES,
  CUBE_EVIDENCE_CATALOG,
  EVIDENCE_LEVEL_SUMMARIES,
  type CubeQueryRequest,
  type CubeSliceResponse,
  type EvidenceCategory,
  type EvidenceLevel,
  type KbManifestStatus,
} from "@/lib/cube";
import { CubeFeatureEvidenceDossier } from "./CubeFeatureEvidenceDossier";

interface IngestionStats {
  totalRawLinesScanned: number;
  sourceCount: number;
  sourceLabels: string[];
}

interface CubeEvidenceCoveragePanelProps {
  request: CubeQueryRequest;
  response: CubeSliceResponse;
  manifest: KbManifestStatus | null;
  ingestionStats?: IngestionStats | null;
  focusedFeatureKey?: string | null;
  onSelectFeatureKey?: (key: string) => void;
}

interface CoverageRow {
  marcador: string;
  nombre_claro: string;
  estado_comparabilidad: string;
  motivo_categoria: string;
  explicacion_clara: string;
  modalidad_sugerida: string;
  fuentes_evidencia: string[];
}

interface CubeNumericalSummary {
  plataforma_codigo: string;
  plataforma_clara: string;
  resumen_en_una_frase: string;
  universo_cubo: {
    total_clinicos: number;
    total_ruido_vigilado: number;
    total_referencias_cubo: number;
    desglose_bloques: Array<{ bloque: string; cantidad: number }>;
    sondas_directas_chip_comercial: number;
    sondas_custom_chip_comercial: number;
    puntos_ciegos_chip_comercial: number;
    puntos_ciegos_exoma: number;
  };
  en_esta_consulta: {
    total_elementos_analizados: number;
    clinicos_del_cubo_presentes: number;
    comparables_directos: number;
    comparables_con_reserva: number;
    total_comparables_utilizables: number;
    no_utilizables_presentes_total: number;
    por_limite_tecnica: number;
    por_ausencia_o_alcance_parcial: number;
    por_calidad_o_incertidumbre: number;
    en_pausa_o_boveda: number;
    descartados_sin_evidencia: number;
  };
  faltantes_del_universo_cubo: {
    total_sin_datos_en_consulta: number;
    no_legibles_por_tecnica_actual: number;
    ausentes_en_archivo_pero_legibles: number;
    lista_no_legibles_tecnica: string[];
    lista_ausentes_archivo: string[];
  };
}

const PLAIN_PLATFORM_FALLBACK: Record<string, string> = {
  DTC_ARRAY_RAW: "Prueba comercial casera de genotipaje (chip tipo tellmeGen / 23andMe)",
  WGS_30X_SHORT: "Secuenciación de genoma completo (WGS 30x)",
  WES: "Secuenciación de exoma completo (WES)",
  NGS_PANEL: "Panel médico dirigido de genes",
  LONG_READ_HIFI: "Secuenciación médica de lectura larga (HiFi)",
  NO_TEST: "Sin prueba genética cargada aún",
};

const EXPECTED_CUBE_DOMAINS = [
  {
    key: "PGX_CARDIO",
    label: "Medicamentos del corazón (clopidogrel, warfarina, estatinas)",
    genes: ["CYP2C19", "VKORC1", "CYP2C9", "SLCO1B1", "ABCG2"],
  },
  {
    key: "PGX_PAIN_PSYCH",
    label: "Analgésicos, antidepresivos y reacciones graves en piel",
    genes: ["CYP2D6", "HLA-B*15:02", "HLA-B*58:01", "HLA-A*31:01"],
  },
  {
    key: "PGX_ONCO_URG",
    label: "Quimioterapia, inmunosupresores, anestesia y antibióticos de oído",
    genes: ["DPYD", "UGT1A1", "NUDT15", "TPMT", "CYP3A5", "RYR1", "MT-RNR1", "G6PD"],
  },
  {
    key: "HEREDITARY",
    label: "Genes hereditarios de alto y moderado impacto (cáncer, colesterol familiar, hierro, coágulos, riñón)",
    genes: [
      "BRCA1",
      "BRCA2",
      "MLH1",
      "MSH2",
      "MSH6",
      "PMS2",
      "PALB2",
      "LDLR",
      "APOB",
      "PCSK9",
      "ATM",
      "CHEK2",
      "HFE",
      "F5",
      "F2",
      "APOL1",
      "ALDH2",
    ],
  },
  {
    key: "PRS_SCORES",
    label: "Puntajes de riesgo acumulado + datos clínicos complementarios",
    genes: ["CAD", "BREAST", "PROSTATE_BARCODE1", "T2D", "CKD", "AF"],
  },
];

function badgeForStatus(status: string, reason: string) {
  if (status === "COMPARABLE_EVALUADO") {
    return {
      cls: "bg-emerald-100 text-emerald-900 ring-1 ring-emerald-300",
      text: "Comparable directamente",
      icon: CheckCircle2,
    };
  }
  if (status === "COMPARABLE_CON_RESERVA") {
    return {
      cls: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
      text: "Comparable con reserva (confirmar en laboratorio)",
      icon: AlertTriangle,
    };
  }
  if (status === "NO_DEFINITIVO_INCERTIDUMBRE") {
    return {
      cls: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
      text: "No definitivo · Incertidumbre (desempate clínico)",
      icon: SlidersHorizontal,
    };
  }
  if (status === "NO_COMPARABLE") {
    const label =
      reason === "POR_LA_TECNICA"
        ? "No utilizable · Límite de la técnica"
        : reason === "POR_CALIDAD_TECNICA"
          ? "No utilizable · Calidad insuficiente"
          : "No utilizable · Ausencia de dato / alcance parcial";
    return {
      cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
      text: label,
      icon: XCircle,
    };
  }
  if (status === "EN_PAUSA_EVIDENCIA_INSUFICIENTE") {
    return {
      cls: "bg-violet-100 text-violet-950 ring-1 ring-violet-300",
      text: "En pausa científica (variante incierta)",
      icon: FileQuestion,
    };
  }
  return {
    cls: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
    text: status === "RESGUARDADO_EN_BOVEDA" ? "Protegido en bóveda" : "Descartado (sin validez clínica)",
    icon: ShieldCheck,
  };
}

type AuditFilter = "ALL" | "USABLE" | "UNUSABLE_TECH_OR_MISSING" | "FILTERED_OR_PAUSED";

function levelBadgeStyle(level: EvidenceLevel): string {
  if (level === 1) return "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300";
  if (level === 2) return "bg-sky-100 text-sky-950 ring-1 ring-sky-300";
  if (level === 3) return "bg-amber-100 text-amber-950 ring-1 ring-amber-300";
  if (level === 4) return "bg-slate-100 text-slate-800 ring-1 ring-slate-300";
  return "bg-rose-100 text-rose-950 ring-1 ring-rose-300";
}

export function CubeEvidenceCoveragePanel({
  request,
  response,
  manifest,
  ingestionStats,
  focusedFeatureKey,
  onSelectFeatureKey,
}: CubeEvidenceCoveragePanelProps) {
  const [auditFilter, setAuditFilter] = useState<AuditFilter>("ALL");
  const [explorerLevel, setExplorerLevel] = useState<EvidenceLevel | "ALL">("ALL");
  const [explorerCat, setExplorerCat] = useState<EvidenceCategory | "ALL">("ALL");
  const [explorerQuery, setExplorerQuery] = useState("");

  const focusDossierFeature = (featureKey: string) => {
    onSelectFeatureKey?.(featureKey);
    if (typeof document !== "undefined") {
      document
        .getElementById("dossier-evidencia-caracteristica")
        ?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  const renderedView = response.rendered_view as {
    auditoria_comparabilidad_cubo?: CoverageRow[];
    resumen_numerico_cubo?: CubeNumericalSummary;
  };

  const rows: CoverageRow[] = useMemo(() => {
    const viewAudit = renderedView?.auditoria_comparabilidad_cubo;
    if (viewAudit && viewAudit.length > 0) return viewAudit;
    return response.cells.map((c) => {
      const ep = c.credibility_verdict.epistemic_state;
      const subs = c.credibility_verdict.subcodes.join(" ").toUpperCase();
      const status =
        ep === "ACTIONABLE_CONFIRMED" || ep === "NEGATIVE_COMPLETE" || ep === "MODIFIER_CALIBRATED"
          ? "COMPARABLE_EVALUADO"
          : ep === "ACTIONABLE_PROVISIONAL_CONFIRM"
            ? "COMPARABLE_CON_RESERVA"
            : ep === "ABSTAIN_DEFER_ORTHOGONAL"
              ? "NO_DEFINITIVO_INCERTIDUMBRE"
              : ep === "INDETERMINATE_BLIND_SPOT"
                ? "NO_COMPARABLE"
                : ep === "VUS_UNCERTAIN_MONITOR"
                  ? "EN_PAUSA_EVIDENCIA_INSUFICIENTE"
                  : ep === "VAULTED_CONDITIONAL"
                    ? "RESGUARDADO_EN_BOVEDA"
                    : "DESCARTADO_SIN_EVIDENCIA";
      const reason =
        subs.includes("ABSENT") ||
        subs.includes("MISSING") ||
        subs.includes("SANGER_1SITE") ||
        subs.includes("UNVALIDATED_NON_CLIA")
          ? "FALTAN_DATOS_O_ALCANCE_PARCIAL"
          : subs.includes("LOW_DP") ||
              subs.includes("GQ") ||
              subs.includes("UNPHASED") ||
              subs.includes("STRAND")
            ? "POR_CALIDAD_TECNICA"
            : "POR_LA_TECNICA";
      return {
        marcador: c.gene_or_domain,
        nombre_claro: c.gene_or_domain,
        estado_comparabilidad: status,
        motivo_categoria: reason,
        explicacion_clara:
          c.credibility_verdict.declared_limits[0] || c.meaning_block.what_it_means_yes,
        modalidad_sugerida:
          c.next_exam_recommendation.modality !== "none"
            ? c.next_exam_recommendation.title
            : "No requiere otro examen genético",
        fuentes_evidencia: c.meaning_block.evidence_citations,
      };
    });
  }, [renderedView, response.cells]);

  const num = renderedView?.resumen_numerico_cubo;
  const platformPlain =
    num?.plataforma_clara ||
    PLAIN_PLATFORM_FALLBACK[request.assay.platform] ||
    request.assay.platform;

  // Fallback derived counts if numerical summary wasn't attached yet
  const totalCubeClinical = num?.universo_cubo.total_clinicos ?? 131;
  const totalCubeNoise = num?.universo_cubo.total_ruido_vigilado ?? 17;
  const totalCubeRefs = num?.universo_cubo.total_referencias_cubo ?? 70;
  const analyzedCount = num?.en_esta_consulta.total_elementos_analizados ?? rows.length;
  const compDirect =
    num?.en_esta_consulta.comparables_directos ??
    rows.filter((r) => r.estado_comparabilidad === "COMPARABLE_EVALUADO").length;
  const compReserve =
    num?.en_esta_consulta.comparables_con_reserva ??
    rows.filter((r) => r.estado_comparabilidad === "COMPARABLE_CON_RESERVA").length;
  const totalUsable = compDirect + compReserve;

  const unusableTech =
    num?.en_esta_consulta.por_limite_tecnica ??
    rows.filter(
      (r) =>
        r.estado_comparabilidad === "NO_COMPARABLE" && r.motivo_categoria === "POR_LA_TECNICA",
    ).length;
  const unusableMissingPartial =
    num?.en_esta_consulta.por_ausencia_o_alcance_parcial ??
    rows.filter(
      (r) =>
        r.estado_comparabilidad === "NO_COMPARABLE" &&
        r.motivo_categoria === "FALTAN_DATOS_O_ALCANCE_PARCIAL",
    ).length;
  const unusableQualityUncertain =
    num?.en_esta_consulta.por_calidad_o_incertidumbre ??
    rows.filter(
      (r) =>
        r.estado_comparabilidad === "NO_DEFINITIVO_INCERTIDUMBRE" ||
        (r.estado_comparabilidad === "NO_COMPARABLE" &&
          r.motivo_categoria === "POR_CALIDAD_TECNICA"),
    ).length;
  const pausedOrVaulted =
    num?.en_esta_consulta.en_pausa_o_boveda ??
    rows.filter(
      (r) =>
        r.estado_comparabilidad === "EN_PAUSA_EVIDENCIA_INSUFICIENTE" ||
        r.estado_comparabilidad === "RESGUARDADO_EN_BOVEDA",
    ).length;
  const discardedNoise =
    num?.en_esta_consulta.descartados_sin_evidencia ??
    rows.filter((r) => r.estado_comparabilidad === "DESCARTADO_SIN_EVIDENCIA").length;

  const absentTotal =
    num?.faltantes_del_universo_cubo.total_sin_datos_en_consulta ??
    Math.max(0, totalCubeClinical - (num?.en_esta_consulta.clinicos_del_cubo_presentes ?? totalUsable));
  const absentBlindTech = num?.faltantes_del_universo_cubo.no_legibles_por_tecnica_actual ?? 0;
  const absentMissingFile =
    num?.faltantes_del_universo_cubo.ausentes_en_archivo_pero_legibles ?? absentTotal;

  // Stacked proportional bar over the full 53 clinical markers of the Cube
  const pctDirect = Math.round((compDirect / Math.max(1, totalCubeClinical)) * 100);
  const pctReserve = Math.round((compReserve / Math.max(1, totalCubeClinical)) * 100);
  const totalBlockedByTech = unusableTech + absentBlindTech;
  const pctTechBlind = Math.round((totalBlockedByTech / Math.max(1, totalCubeClinical)) * 100);
  const pctAbsentFile = Math.max(0, 100 - pctDirect - pctReserve - pctTechBlind);

  const filteredRows = useMemo(() => {
    if (auditFilter === "ALL") return rows;
    if (auditFilter === "USABLE") {
      return rows.filter(
        (r) =>
          r.estado_comparabilidad === "COMPARABLE_EVALUADO" ||
          r.estado_comparabilidad === "COMPARABLE_CON_RESERVA",
      );
    }
    if (auditFilter === "UNUSABLE_TECH_OR_MISSING") {
      return rows.filter(
        (r) =>
          r.estado_comparabilidad === "NO_COMPARABLE" ||
          r.estado_comparabilidad === "NO_DEFINITIVO_INCERTIDUMBRE",
      );
    }
    return rows.filter(
      (r) =>
        r.estado_comparabilidad === "DESCARTADO_SIN_EVIDENCIA" ||
        r.estado_comparabilidad === "EN_PAUSA_EVIDENCIA_INSUFICIENTE" ||
        r.estado_comparabilidad === "RESGUARDADO_EN_BOVEDA",
    );
  }, [auditFilter, rows]);

  const presentSet = useMemo(
    () => new Set(response.cells.map((c) => c.gene_or_domain.toUpperCase())),
    [response.cells],
  );

  const filteredExplorerVars = useMemo(() => {
    const q = explorerQuery.trim().toLowerCase();
    return COMPLETE_EVIDENCE_VARIABLES.filter((item) => {
      if (explorerLevel !== "ALL" && item.level !== explorerLevel) return false;
      if (explorerCat !== "ALL" && item.category !== explorerCat) return false;
      if (!q) return true;
      return (
        item.symbol.toLowerCase().includes(q) ||
        item.plainName.toLowerCase().includes(q) ||
        item.clinicalSummary.toLowerCase().includes(q) ||
        item.knownExamples.toLowerCase().includes(q) ||
        item.scientificSources.toLowerCase().includes(q) ||
        item.categoryLabel.toLowerCase().includes(q)
      );
    });
  }, [explorerCat, explorerLevel, explorerQuery]);

  const totalExploredGenes = useMemo(
    () => filteredExplorerVars.reduce((acc, item) => acc + item.variableCount, 0),
    [filteredExplorerVars],
  );
  const missingLabs: string[] = [];
  if (!request.patient.labs?.lpa_mg_dl) missingLabs.push("Lipoproteína(a)");
  if (!request.patient.labs?.ldl_mg_dl) missingLabs.push("Colesterol LDL / ApoB");
  if (!request.patient.bmi && !request.patient.weight_kg)
    missingLabs.push("Peso / Índice de Masa Corporal");
  if (!request.patient.egfr) missingLabs.push("Función renal (creatinina / filtrado glomerular)");

  return (
    <div className="space-y-5">
      {/* Header Banner (Zero raw technical codes) */}
      <div className="rounded-3xl bg-gradient-to-r from-indigo-600 via-violet-600 to-teal-600 p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1.5">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-0.5 text-xs font-extrabold">
              <Microscope className="h-3.5 w-3.5" />
              Módulo de Evidencia, Jerarquía y Comparabilidad con el Cubo
            </span>
            <h2 className="text-lg font-extrabold sm:text-xl">
              Evidencia por característica, jerarquía accionable y cobertura real de tu prueba
            </h2>
            <p className="max-w-3xl text-xs leading-relaxed text-white/95 sm:text-sm">
              Tipo de prueba evaluada: <strong>{platformPlain}</strong>{" "}
              <span className="text-[10px] text-white/75">(Ref.: {request.assay.platform})</span>.{" "}
              {num?.resumen_en_una_frase}
            </p>
          </div>
          {manifest && (
            <div className="rounded-2xl bg-white/15 px-3.5 py-2.5 text-xs backdrop-blur-xs">
              <p className="font-extrabold">Base científica verificada ✓</p>
              <p className="text-[11px] text-white/85">
                {manifest.table_count} tablas clínicas · versión {manifest.kb_version}
              </p>
              <p className="font-mono text-[10px] text-white/80">
                Huella digital: {manifest.bundle_sha256.slice(0, 14)}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* CENTERPIECE: Feature-Centered Evidence Dossier & 5-Grade Cube Hierarchy (Grado A -> E) */}
      <CubeFeatureEvidenceDossier
        request={request}
        response={response}
        focusedFeatureKey={focusedFeatureKey}
        onSelectFeatureKey={onSelectFeatureKey}
      />

      {/* NEW: Executive Numerical Accounting Dashboard */}
      <section className="rounded-3xl border border-indigo-200 bg-white p-4 shadow-xs sm:p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
            <BarChart3 className="h-5 w-5 text-indigo-600" />
            Balance numérico exacto: tu prueba frente al Cubo completo
          </h3>
          {ingestionStats && ingestionStats.totalRawLinesScanned > 0 ? (
            <span className="rounded-full bg-teal-100 px-3 py-1 text-xs font-extrabold text-teal-950">
              Archivo local escaneado: {ingestionStats.totalRawLinesScanned.toLocaleString("es-ES")}{" "}
              líneas / variantes leídas en tu dispositivo
            </span>
          ) : (
            <span className="rounded-full bg-slate-100 px-3 py-1 text-[11px] font-bold text-slate-600">
              Caso de ejemplo / consulta activa ({analyzedCount} marcadores ingresados)
            </span>
          )}
        </div>

        {/* 4 Big Crystal-Clear KPI Cards */}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {/* KPI 1: Cube Universe */}
          <div className="rounded-2xl border border-indigo-200 bg-indigo-50/70 p-4">
            <p className="text-[11px] font-extrabold uppercase tracking-wide text-indigo-900">
              1. Total que contiene el Cubo
            </p>
            <p className="mt-1 text-3xl font-black text-indigo-950">
              {totalCubeClinical}{" "}
              <span className="text-sm font-bold text-indigo-700">clínicos</span>
            </p>
            <p className="mt-1 text-xs leading-snug text-slate-700">
              + <strong>{totalCubeNoise}</strong> marcadores de marketing vigilados para descartar (
              <strong>{totalCubeRefs}</strong> referencias totales auditadas).
            </p>
          </div>

          {/* KPI 2: Analyzed in this query / file */}
          <div className="rounded-2xl border border-sky-200 bg-sky-50/70 p-4">
            <p className="text-[11px] font-extrabold uppercase tracking-wide text-sky-900">
              2. Datos analizados hoy
            </p>
            <p className="mt-1 text-3xl font-black text-sky-950">
              {analyzedCount}{" "}
              <span className="text-sm font-bold text-sky-700">marcadores</span>
            </p>
            <p className="mt-1 text-xs leading-snug text-slate-700">
              {ingestionStats && ingestionStats.totalRawLinesScanned > 0
                ? `Extraídos de ${ingestionStats.totalRawLinesScanned.toLocaleString("es-ES")} líneas de ${ingestionStats.sourceCount} fuente(s) cargada(s).`
                : "Elementos recibidos en este perfil y cruzados contra las 7 tablas del Cubo."}
            </p>
          </div>

          {/* KPI 3: Usable / Comparable */}
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/80 p-4">
            <p className="text-[11px] font-extrabold uppercase tracking-wide text-emerald-900">
              3. SÍ se pueden comparar
            </p>
            <p className="mt-1 text-3xl font-black text-emerald-950">
              {totalUsable}{" "}
              <span className="text-sm font-bold text-emerald-700">de {analyzedCount}</span>
            </p>
            <p className="mt-1 text-xs leading-snug text-slate-700">
              <strong className="text-emerald-900">{compDirect}</strong> directos y confiables ·{" "}
              <strong className="text-amber-800">{compReserve}</strong> orientativos (confirmar en
              laboratorio médico).
            </p>
          </div>

          {/* KPI 4: Cannot be used (Technique + Absence + Quality) */}
          <div className="rounded-2xl border border-rose-200 bg-rose-50/70 p-4">
            <p className="text-[11px] font-extrabold uppercase tracking-wide text-rose-900">
              4. NO utilizables / Sin cobertura
            </p>
            <p className="mt-1 text-3xl font-black text-rose-950">
              {unusableTech + unusableMissingPartial + unusableQualityUncertain + absentTotal}{" "}
              <span className="text-sm font-bold text-rose-700">en total</span>
            </p>
            <p className="mt-1 text-xs leading-snug text-slate-700">
              <strong>{unusableTech + absentBlindTech}</strong> por límite de la técnica ·{" "}
              <strong>{unusableMissingPartial + absentMissingFile}</strong> por ausencia del dato ·{" "}
              <strong>{unusableQualityUncertain}</strong> por calidad/incertidumbre.
            </p>
          </div>
        </div>

        {/* Visual Coverage Bar across the 53 clinical Cube markers */}
        <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-4 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <p className="font-extrabold text-slate-900">
              Cobertura real sobre los {totalCubeClinical} marcadores clínicos del Cubo
            </p>
            <span className="font-bold text-slate-600">
              {Math.min(100, pctDirect + pctReserve)} % comparable hoy ·{" "}
              {Math.max(0, 100 - Math.min(100, pctDirect + pctReserve))} % sin cobertura o no legible
            </span>
          </div>
          <div className="flex h-4 w-full overflow-hidden rounded-full bg-slate-200">
            {pctDirect > 0 && (
              <div
                style={{ width: `${pctDirect}%` }}
                className="bg-emerald-500"
                title={`Comparables directamente: ${compDirect}`}
              />
            )}
            {pctReserve > 0 && (
              <div
                style={{ width: `${pctReserve}%` }}
                className="bg-amber-400"
                title={`Comparables con reserva: ${compReserve}`}
              />
            )}
            {pctTechBlind > 0 && (
              <div
                style={{ width: `${pctTechBlind}%` }}
                className="bg-rose-400"
                title={`No legibles por límite de la técnica: ${totalBlockedByTech}`}
              />
            )}
            {pctAbsentFile > 0 && (
              <div
                style={{ width: `${pctAbsentFile}%` }}
                className="bg-slate-300"
                title={`Ausentes en este archivo/caso: ${absentMissingFile}`}
              />
            )}
          </div>
          <div className="flex flex-wrap gap-3 text-[11px] font-semibold text-slate-700">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
              Comparables directo ({compDirect})
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
              Con reserva / confirmar ({compReserve})
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-rose-400" />
              Límite físico de tu técnica ({totalBlockedByTech})
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-slate-400" />
              Ausentes en archivo/caso ({absentMissingFile})
            </span>
          </div>
        </div>

        {/* Exact Reason-by-Reason Breakdown Table (Why items could NOT be used) */}
        <div className="grid gap-3 md:grid-cols-2">
          {/* Left: Exact breakdown of the analyzed items */}
          <div className="rounded-2xl border border-slate-200 bg-white p-3.5 text-xs space-y-2">
            <p className="font-extrabold text-slate-900">
              Desglose exacto de los {analyzedCount} elementos analizados en esta consulta
            </p>
            <ul className="space-y-1.5 text-slate-700">
              <li className="flex items-center justify-between rounded-lg bg-emerald-50 px-2.5 py-1.5">
                <span>Comparables y evaluados directamente</span>
                <strong className="text-emerald-900">{compDirect}</strong>
              </li>
              <li className="flex items-center justify-between rounded-lg bg-amber-50 px-2.5 py-1.5">
                <span>Comparables con reserva (pendientes de laboratorio médico)</span>
                <strong className="text-amber-950">{compReserve}</strong>
              </li>
              <li className="flex items-center justify-between rounded-lg bg-rose-50 px-2.5 py-1.5">
                <span>No utilizables por límite físico de la técnica</span>
                <strong className="text-rose-900">{unusableTech}</strong>
              </li>
              <li className="flex items-center justify-between rounded-lg bg-rose-50/70 px-2.5 py-1.5">
                <span>No utilizables por ausencia de dato o alcance parcial</span>
                <strong className="text-rose-900">{unusableMissingPartial}</strong>
              </li>
              <li className="flex items-center justify-between rounded-lg bg-sky-50 px-2.5 py-1.5">
                <span>Calidad insuficiente o incertidumbre (pide análisis clínico directo)</span>
                <strong className="text-sky-900">{unusableQualityUncertain}</strong>
              </li>
              <li className="flex items-center justify-between rounded-lg bg-violet-50 px-2.5 py-1.5">
                <span>En pausa científica (variante incierta) o protegidos en bóveda</span>
                <strong className="text-violet-900">{pausedOrVaulted}</strong>
              </li>
              <li className="flex items-center justify-between rounded-lg bg-slate-100 px-2.5 py-1.5">
                <span>Descartados a propósito (sin validez científica / marketing)</span>
                <strong className="text-slate-900">{discardedNoise}</strong>
              </li>
            </ul>
          </div>

          {/* Right: What is inside the Cube Universe + Missing breakdown */}
          <div className="rounded-2xl border border-slate-200 bg-white p-3.5 text-xs space-y-2">
            <p className="flex items-center gap-1.5 font-extrabold text-slate-900">
              <Layers className="h-4 w-4 text-indigo-600" />
              Qué contiene el Cubo completo ({totalCubeRefs} referencias en 7 tablas)
            </p>
            <ul className="space-y-1.5 text-slate-700">
              {(
                num?.universo_cubo.desglose_bloques || [
                  { bloque: "Respuesta a medicamentos (farmacogenética)", cantidad: 17 },
                  { bloque: "Genes hereditarios de alto impacto", cantidad: 19 },
                  { bloque: "Genes hereditarios de impacto moderado", cantidad: 5 },
                  { bloque: "Modificadores etiológicos y de hábitos", cantidad: 6 },
                  { bloque: "Puntajes de riesgo acumulado calibrados", cantidad: 6 },
                  { bloque: "Marcadores sin validez vigilados para descartar", cantidad: 17 },
                ]
              ).map((b) => (
                <li
                  key={b.bloque}
                  className="flex items-center justify-between rounded-lg bg-slate-50 px-2.5 py-1.5"
                >
                  <span>{b.bloque}</span>
                  <strong className="text-indigo-950">{b.cantidad}</strong>
                </li>
              ))}
            </ul>
            <div className="rounded-xl bg-amber-50 p-2.5 text-[11px] leading-relaxed text-amber-950 ring-1 ring-amber-200">
              <strong>De los {absentTotal} marcadores clínicos que NO vinieron hoy:</strong>{" "}
              <strong>{absentBlindTech}</strong> ni siquiera los puede leer tu técnica actual (
              <em>límite técnico</em>) y <strong>{absentMissingFile}</strong> simplemente no estaban
              incluidos en el archivo o caso cargado (<em>ausencia de dato</em>).
            </div>
          </div>
        </div>
      </section>

      {/* Section 1: Item-by-Item Comparability Matrix with Quick Filter */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
            <BookOpenCheck className="h-5 w-5 text-indigo-600" />
            1. Detalle uno por uno de los {rows.length} elementos analizados
          </h3>
          <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
            <Filter className="h-3.5 w-3.5 text-slate-400" />
            {(
              [
                ["ALL", `Todos (${rows.length})`],
                ["USABLE", `Comparables (${totalUsable})`],
                [
                  "UNUSABLE_TECH_OR_MISSING",
                  `No utilizables (${unusableTech + unusableMissingPartial + unusableQualityUncertain})`,
                ],
                [
                  "FILTERED_OR_PAUSED",
                  `Descartados / En pausa (${pausedOrVaulted + discardedNoise})`,
                ],
              ] as const
            ).map(([k, label]) => (
              <button
                key={k}
                type="button"
                onClick={() => setAuditFilter(k)}
                className={`rounded-full px-2.5 py-1 font-bold transition ${
                  auditFilter === k
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-indigo-50"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-3 space-y-2.5">
          {filteredRows.length === 0 ? (
            <p className="rounded-xl bg-slate-50 p-4 text-center text-xs font-semibold text-slate-500">
              No hay elementos en esta categoría para la consulta actual.
            </p>
          ) : (
            filteredRows.map((r, idx) => {
              const b = badgeForStatus(r.estado_comparabilidad, r.motivo_categoria);
              const Icon = b.icon;
              return (
                <div
                  key={`${r.marcador}-${idx}`}
                  className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="text-sm font-extrabold text-slate-900">
                        {r.nombre_claro}
                      </span>
                      <span className="ml-2 font-mono text-[10px] font-semibold text-slate-500">
                        ({r.marcador})
                      </span>
                    </div>
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${b.cls}`}
                    >
                      <Icon className="h-3.5 w-3.5" />
                      {b.text}
                    </span>
                  </div>
                  <p className="mt-1.5 leading-relaxed text-slate-700">{r.explicacion_clara}</p>
                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 pt-2 text-[11px]">
                    <span className="font-semibold text-teal-900">
                      Cómo resolver o confirmar: {r.modalidad_sugerida}
                    </span>
                    <div className="flex flex-wrap items-center gap-2">
                      {r.fuentes_evidencia.length > 0 && (
                        <span className="text-slate-500">
                          Guías: {r.fuentes_evidencia.join(" · ")}
                        </span>
                      )}
                      <button
                        type="button"
                        onClick={() => focusDossierFeature(r.marcador)}
                        className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2 py-1 text-[11px] font-extrabold text-indigo-900 ring-1 ring-indigo-200 transition hover:bg-indigo-100"
                      >
                        Ver dossier y jerarquía
                        <ArrowUpRight className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </section>

      {/* Section 2: What the Cube CAN evaluate that was NOT present in this file / query */}
      <section className="rounded-2xl border border-amber-200 bg-amber-50/50 p-4 shadow-2xs sm:p-5 space-y-3">
        <div>
          <h3 className="flex items-center gap-2 text-sm font-extrabold text-amber-950 sm:text-base">
            <FileQuestion className="h-5 w-5 text-amber-600" />
            2. Los {absentTotal} marcadores clínicos del Cubo que NO vinieron en esta consulta
          </h3>
          <p className="mt-1 text-xs text-slate-700">
            Que un gen aparezca aquí significa que <strong>no había datos disponibles</strong> (no
            significa que sea negativo ni positivo). Separamos los que{" "}
            <strong>no se pueden leer por la técnica</strong> de los que{" "}
            <strong>faltan por ausencia en el archivo</strong>:
          </p>
        </div>

        {num && (
          <div className="grid gap-2.5 sm:grid-cols-2">
            <div className="rounded-xl border border-rose-200 bg-white p-3.5 text-xs">
              <p className="font-extrabold text-rose-900">
                No legibles por límite físico de tu técnica actual (
                {num.faltantes_del_universo_cubo.no_legibles_por_tecnica_actual})
              </p>
              <p className="mt-1 text-[11px] text-slate-600">
                Aunque buscaras más en el mismo estudio, esta tecnología no logra medirlos con
                seguridad clínica:
              </p>
              <p className="mt-1.5 font-mono text-[11px] text-rose-950">
                {num.faltantes_del_universo_cubo.lista_no_legibles_tecnica.length > 0
                  ? num.faltantes_del_universo_cubo.lista_no_legibles_tecnica.join(", ")
                  : "Ninguno: tu plataforma actual cubre estos marcadores."}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs">
              <p className="font-extrabold text-slate-900">
                Ausentes en el archivo o caso cargado (
                {num.faltantes_del_universo_cubo.ausentes_en_archivo_pero_legibles})
              </p>
              <p className="mt-1 text-[11px] text-slate-600">
                No vinieron cargados en este análisis (pueden agregarse si subes tu archivo completo
                o un informe médico):
              </p>
              <p className="mt-1.5 font-mono text-[11px] text-slate-800">
                {num.faltantes_del_universo_cubo.lista_ausentes_archivo.length > 0
                  ? num.faltantes_del_universo_cubo.lista_ausentes_archivo.join(", ")
                  : "Todos los demás marcadores ya fueron revisados ✓"}
              </p>
            </div>
          </div>
        )}

        <div className="grid gap-2.5 sm:grid-cols-2">
          {EXPECTED_CUBE_DOMAINS.map((dom) => {
            const present = dom.genes.filter((g) => presentSet.has(g));
            const absent = dom.genes.filter((g) => !presentSet.has(g));
            return (
              <div key={dom.key} className="rounded-xl bg-white p-3.5 text-xs ring-1 ring-amber-200/80">
                <p className="font-extrabold text-slate-900">{dom.label}</p>
                <p className="mt-1 text-emerald-800">
                  <strong>Con datos ({present.length}/{dom.genes.length}):</strong>{" "}
                  {present.length > 0 ? present.join(", ") : "Ninguno cargado aún"}
                </p>
                <p className="mt-1 text-slate-600">
                  <strong>Sin datos ({absent.length}):</strong>{" "}
                  {absent.length > 0 ? absent.join(", ") : "Cobertura completa del grupo ✓"}
                </p>
              </div>
            );
          })}
        </div>

        {missingLabs.length > 0 && (
          <div className="rounded-xl bg-white p-3 text-xs text-slate-800 ring-1 ring-amber-300">
            <strong className="text-amber-950">
              Datos clínicos complementarios recomendados para afinar tus puntajes:
            </strong>{" "}
            {missingLabs.join(" · ")}. Puedes agregarlos arriba en el panel{" "}
            <em>«Tus Datos Clínicos y Ancestría»</em>.
          </div>
        )}
      </section>

      {/* Section 3: Interactive Explorer of ALL Actionable Genetic Variables by Evidence Level */}
      <section className="rounded-3xl border border-teal-200 bg-white p-4 shadow-xs sm:p-5 space-y-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
              <Sparkles className="h-5 w-5 text-teal-600" />
              3. Explorador Completo de Variables Genéticas y su Nivel de Evidencia (Niveles 1 a 5)
            </h3>
            <span className="rounded-full bg-teal-100 px-3 py-0.5 text-xs font-extrabold text-teal-950">
              Mostrando {filteredExplorerVars.length} fichas ({totalExploredGenes} variables/genes)
            </span>
          </div>
          <p className="text-xs leading-relaxed text-slate-600">
            Además de los <strong>{totalCubeClinical}</strong> marcadores clínicos que evalúa el motor
            del Cubo v3.2 hoy, aquí puedes explorar <strong>toda la evidencia genética validada (2025–2026)</strong>:
            qué sí sirve en medicina (Nivel 1 y 2), qué está debatido (Nivel 3), qué es solo curiosidad
            (Nivel 4) y qué está refutado (Nivel 5). Haz clic en cualquier nivel para filtrar:
          </p>
        </div>

        {/* 5 Clickable Evidence Level Summary Cards */}
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
          {EVIDENCE_LEVEL_SUMMARIES.map((lvl) => {
            const active = explorerLevel === lvl.level;
            return (
              <button
                key={lvl.level}
                type="button"
                onClick={() =>
                  setExplorerLevel((prev) => (prev === lvl.level ? "ALL" : lvl.level))
                }
                className={`rounded-2xl border p-3 text-left transition ${
                  active
                    ? "border-teal-600 bg-teal-50/70 ring-2 ring-teal-500/40"
                    : "border-slate-200 bg-slate-50/70 hover:border-teal-400 hover:bg-white"
                }`}
              >
                <span
                  className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-extrabold ${lvl.toneClass}`}
                >
                  {lvl.badgeText}
                </span>
                <p className="mt-1.5 text-xs font-extrabold text-slate-900">
                  {lvl.totalActionableCountLabel}
                </p>
                <p className="mt-1 text-[11px] leading-snug text-slate-600">{lvl.consensusRule}</p>
              </button>
            );
          })}
        </div>

        {/* Search Input + Category Filter Pills */}
        <div className="space-y-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={explorerQuery}
              onChange={(e) => setExplorerQuery(e.target.value)}
              placeholder="Buscar cualquier gen, medicamento o tema (ej. clopidogrel, BRCA1, sertralina, celiaquía, embarazo, cafeína, MTHFR)…"
              className="w-full rounded-2xl border border-slate-300 bg-slate-50/60 py-2.5 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-teal-500 focus:bg-white focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
            {(
              [
                ["ALL", "Todas las áreas"],
                ["MEDICAMENTOS", "Medicamentos (24)"],
                ["HEREDITARIO_ACMG", "Hereditarios ACMG (84) + Moderados (5)"],
                ["PORTADORES_REPRODUCTIVO", "Portadores / Embarazo (113)"],
                ["RIESGO_ACUMULADO_PRS", "Riesgo acumulado PRS (10)"],
                ["HABITOS_Y_MODIFICADORES", "Modificadores y rasgos"],
                ["DESCARTADOS_SIN_VALIDEZ", "Descartados / Marketing (17)"],
              ] as const
            ).map(([catKey, label]) => (
              <button
                key={catKey}
                type="button"
                onClick={() => setExplorerCat(catKey)}
                className={`rounded-full px-3 py-1 font-bold transition ${
                  explorerCat === catKey
                    ? "bg-teal-600 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-teal-50"
                }`}
              >
                {label}
              </button>
            ))}
            {(explorerLevel !== "ALL" || explorerCat !== "ALL" || explorerQuery.trim() !== "") && (
              <button
                type="button"
                onClick={() => {
                  setExplorerLevel("ALL");
                  setExplorerCat("ALL");
                  setExplorerQuery("");
                }}
                className="rounded-full bg-rose-50 px-2.5 py-1 font-bold text-rose-700 hover:bg-rose-100"
              >
                Limpiar filtros
              </button>
            )}
          </div>
        </div>

        {/* Explorable Variable Cards */}
        <div className="grid gap-3 md:grid-cols-2">
          {filteredExplorerVars.length === 0 ? (
            <p className="col-span-full rounded-2xl bg-slate-50 p-5 text-center text-xs font-semibold text-slate-500">
              No encontramos variables que coincidan con «{explorerQuery}». Prueba con un nombre de
              medicamento, enfermedad o gen (ej. warfarina, mama, corazón, hierro, MTHFR).
            </p>
          ) : (
            filteredExplorerVars.map((item) => {
              const inCurrentQuery = item.matchTokens.some((tok) =>
                presentSet.has(tok.toUpperCase()),
              );
              return (
                <div
                  key={item.id}
                  className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-gradient-to-br from-white to-slate-50/70 p-4 text-xs space-y-2"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-extrabold ${levelBadgeStyle(item.level)}`}
                      >
                        {item.levelLabel}
                      </span>
                      <div className="flex flex-wrap items-center gap-1">
                        {inCurrentQuery && (
                          <span className="rounded-full bg-teal-600 px-2 py-0.5 text-[10px] font-extrabold text-white">
                            Evaluado hoy ✓
                          </span>
                        )}
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                            item.engineStatus === "ACTIVO_EN_MOTOR_V31"
                              ? "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200"
                              : item.engineStatus === "FILTRADO_AUTOMATICAMENTE"
                                ? "bg-rose-50 text-rose-800 ring-1 ring-rose-200"
                                : "bg-indigo-50 text-indigo-800 ring-1 ring-indigo-200"
                          }`}
                        >
                          {item.engineStatus === "ACTIVO_EN_MOTOR_V31"
                            ? "Activo en Cubo v3.2"
                            : item.engineStatus === "FILTRADO_AUTOMATICAMENTE"
                              ? "Filtrado por el Cubo"
                              : "Catálogo de referencia"}
                        </span>
                      </div>
                    </div>

                    <div>
                      <h4 className="text-sm font-extrabold text-slate-900">{item.plainName}</h4>
                      <p className="mt-0.5 font-mono text-[11px] font-semibold text-indigo-800">
                        {item.symbol}
                        {item.variableCount > 1 && (
                          <span className="ml-1.5 rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] text-indigo-900">
                            {item.variableCount} genes/variables
                          </span>
                        )}
                      </p>
                    </div>

                    <p className="leading-relaxed text-slate-700">{item.clinicalSummary}</p>

                    <p className="rounded-xl bg-slate-100/80 px-2.5 py-1.5 text-[11px] text-slate-800">
                      <strong>Ejemplos / aplicación:</strong> {item.knownExamples}
                    </p>
                  </div>

                  <div className="space-y-1.5 border-t border-slate-200/80 pt-2 text-[11px]">
                    <p className="text-teal-950">
                      <strong>Qué técnica logra leerlo:</strong> {item.readableBy}
                    </p>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-semibold text-slate-500">
                        Respaldo: {item.scientificSources}
                      </p>
                      <button
                        type="button"
                        onClick={() => focusDossierFeature(item.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2 py-1 text-[11px] font-extrabold text-indigo-900 ring-1 ring-indigo-200 transition hover:bg-indigo-100"
                      >
                        Abrir ficha completa
                        <ArrowUpRight className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </section>

      {/* Section 4: Transparent Scientific Evidence Catalog (7 Verified Knowledge Tables) */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
          <Database className="h-5 w-5 text-teal-600" />
          4. Las 7 Tablas Verificadas del Motor del Cubo (auditoría abierta)
        </h3>
        <p className="mt-1 text-xs text-slate-600">
          El Cubo no usa cajas negras: cada conclusión se basa en reglas deterministas públicas
          verificadas por huella criptográfica.
        </p>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {CUBE_EVIDENCE_CATALOG.map((item) => (
            <div
              key={item.id}
              className="space-y-1.5 rounded-2xl border border-slate-200 bg-gradient-to-br from-white to-slate-50/80 p-3.5 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <h4 className="font-extrabold text-slate-900">{item.plainTitle}</h4>
                <span className="rounded-md bg-teal-50 px-1.5 py-0.5 font-mono text-[10px] font-bold text-teal-800">
                  {item.tableName}
                </span>
              </div>
              <p className="text-slate-700">{item.whatItEvaluates}</p>
              <p className="font-semibold text-indigo-900">Evidencia: {item.scientificSources}</p>
              <p className="text-[11px] text-amber-900">Límite honesto: {item.limitationNote}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
