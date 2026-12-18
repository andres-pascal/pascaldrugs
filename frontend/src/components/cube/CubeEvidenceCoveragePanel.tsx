"use client";

import {
  AlertTriangle,
  BookOpenCheck,
  CheckCircle2,
  Database,
  FileQuestion,
  Microscope,
  ShieldCheck,
  SlidersHorizontal,
  XCircle,
} from "lucide-react";
import {
  CUBE_EVIDENCE_CATALOG,
  type CubeQueryRequest,
  type CubeSliceResponse,
  type KbManifestStatus,
} from "@/lib/cube";

interface CubeEvidenceCoveragePanelProps {
  request: CubeQueryRequest;
  response: CubeSliceResponse;
  manifest: KbManifestStatus | null;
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
    genes: ["DPYD", "UGT1A1", "NUDT15", "TPMT", "RYR1", "MT-RNR1", "G6PD"],
  },
  {
    key: "HEREDITARY",
    label: "Genes hereditarios de alto impacto (cáncer, colesterol familiar, hierro, coágulos)",
    genes: ["BRCA1", "BRCA2", "MLH1", "PALB2", "LDLR", "ATM", "HFE", "F5", "APOL1"],
  },
  {
    key: "PRS_SCORES",
    label: "Puntajes de riesgo acumulado + datos clínicos complementarios",
    genes: ["CAD", "BREAST", "PROSTATE_BARCODE1", "T2D", "CKD"],
  },
];

function badgeForStatus(status: string, reason: string) {
  if (status === "COMPARABLE_EVALUADO") {
    return {
      cls: "bg-emerald-100 text-emerald-900 ring-1 ring-emerald-300",
      text: "Comparable y evaluado",
      icon: CheckCircle2,
    };
  }
  if (status === "COMPARABLE_CON_RESERVA") {
    return {
      cls: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
      text: "Evaluado con reserva (confirmar)",
      icon: AlertTriangle,
    };
  }
  if (status === "NO_DEFINITIVO_INCERTIDUMBRE") {
    return {
      cls: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
      text: "Incertidumbre — desempate clínico",
      icon: SlidersHorizontal,
    };
  }
  if (status === "NO_COMPARABLE") {
    const label =
      reason === "POR_LA_TECNICA"
        ? "No comparable · Límite de técnica"
        : reason === "POR_CALIDAD_TECNICA"
          ? "No comparable · Calidad insuficiente"
          : "No comparable · Faltan datos / alcance parcial";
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

export function CubeEvidenceCoveragePanel({
  request,
  response,
  manifest,
}: CubeEvidenceCoveragePanelProps) {
  // Build comparability rows from rendered_view if present, otherwise derive cleanly from response.cells
  const viewAudit = (response.rendered_view as { auditoria_comparabilidad_cubo?: CoverageRow[] })
    ?.auditoria_comparabilidad_cubo;

  const rows: CoverageRow[] =
    viewAudit && viewAudit.length > 0
      ? viewAudit
      : response.cells.map((c) => {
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
            subs.includes("ABSENT") || subs.includes("MISSING") || subs.includes("SANGER_1SITE") || subs.includes("UNVALIDATED_NON_CLIA")
              ? "FALTAN_DATOS_O_ALCANCE_PARCIAL"
              : subs.includes("LOW_DP") || subs.includes("GQ") || subs.includes("UNPHASED") || subs.includes("STRAND")
                ? "POR_CALIDAD_TECNICA"
                : "POR_LA_TECNICA";
          return {
            marcador: c.gene_or_domain,
            nombre_claro: c.gene_or_domain,
            estado_comparabilidad: status,
            motivo_categoria: reason,
            explicacion_clara: c.credibility_verdict.declared_limits[0] || c.meaning_block.what_it_means_yes,
            modalidad_sugerida:
              c.next_exam_recommendation.modality !== "none"
                ? c.next_exam_recommendation.title
                : "No requiere otro examen genético",
            fuentes_evidencia: c.meaning_block.evidence_citations,
          };
        });

  const presentSet = new Set(response.cells.map((c) => c.gene_or_domain.toUpperCase()));
  const missingLabs: string[] = [];
  if (!request.patient.labs?.lpa_mg_dl) missingLabs.push("Lipoproteína(a) [Lp(a)]");
  if (!request.patient.labs?.ldl_mg_dl) missingLabs.push("Colesterol LDL / ApoB");
  if (!request.patient.bmi && !request.patient.weight_kg) missingLabs.push("Peso / Índice de Masa Corporal");
  if (!request.patient.egfr) missingLabs.push("Función renal (eGFR / creatinina)");

  return (
    <div className="space-y-5">
      {/* Header Banner */}
      <div className="rounded-3xl bg-gradient-to-r from-indigo-600 via-violet-600 to-teal-600 p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-0.5 text-xs font-extrabold">
              <Microscope className="h-3.5 w-3.5" />
              Módulo de Evidencia y Comparabilidad con el Cubo
            </span>
            <h2 className="text-lg font-extrabold sm:text-xl">
              ¿Qué datos pudimos comparar y por qué algunos no se pueden comparar?
            </h2>
            <p className="max-w-2xl text-xs text-white/90 sm:text-sm">
              Aquí ves con total transparencia qué se evaluó desde tu prueba ({request.assay.platform}), qué faltó por{" "}
              <strong>ausencia de datos</strong>, por <strong>límite de la técnica</strong> o por{" "}
              <strong>calidad insuficiente</strong>, y qué guías científicas respaldan cada conclusión.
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

      {/* Section 1: Item-by-Item Comparability Matrix */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
          <BookOpenCheck className="h-5 w-5 text-indigo-600" />
          1. Auditoría de tus datos actuales frente al Cubo ({rows.length} elementos revisados)
        </h3>
        <div className="mt-3 space-y-2.5">
          {rows.map((r, idx) => {
            const b = badgeForStatus(r.estado_comparabilidad, r.motivo_categoria);
            const Icon = b.icon;
            return (
              <div
                key={`${r.marcador}-${idx}`}
                className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="text-sm font-extrabold text-slate-900">{r.nombre_claro}</span>
                    <span className="ml-2 font-mono text-[10px] font-semibold text-slate-500">
                      ({r.marcador})
                    </span>
                  </div>
                  <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${b.cls}`}>
                    <Icon className="h-3.5 w-3.5" />
                    {b.text}
                  </span>
                </div>
                <p className="mt-1.5 leading-relaxed text-slate-700">{r.explicacion_clara}</p>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 pt-2 text-[11px]">
                  <span className="font-semibold text-teal-900">
                    Cómo resolver o confirmar: {r.modalidad_sugerida}
                  </span>
                  {r.fuentes_evidencia.length > 0 && (
                    <span className="text-slate-500">
                      Guías: {r.fuentes_evidencia.join(" · ")}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Section 2: What the Cube CAN evaluate that was NOT present in this file / query */}
      <section className="rounded-2xl border border-amber-200 bg-amber-50/50 p-4 shadow-2xs sm:p-5">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-amber-950 sm:text-base">
          <FileQuestion className="h-5 w-5 text-amber-600" />
          2. Qué áreas del Cubo NO tienen datos todavía en esta consulta
        </h3>
        <p className="mt-1 text-xs text-slate-700">
          Si un gen o análisis aparece abajo, significa que <strong>no estaba incluido en el archivo o formulario actual</strong> (no significa que sea negativo ni positivo).
        </p>

        <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
          {EXPECTED_CUBE_DOMAINS.map((dom) => {
            const present = dom.genes.filter((g) => presentSet.has(g));
            const absent = dom.genes.filter((g) => !presentSet.has(g));
            return (
              <div key={dom.key} className="rounded-xl bg-white p-3.5 text-xs ring-1 ring-amber-200/80">
                <p className="font-extrabold text-slate-900">{dom.label}</p>
                <p className="mt-1 text-emerald-800">
                  <strong>Con datos ({present.length}):</strong>{" "}
                  {present.length > 0 ? present.join(", ") : "Ninguno cargado aún"}
                </p>
                <p className="mt-1 text-slate-600">
                  <strong>Sin datos en esta consulta ({absent.length}):</strong>{" "}
                  {absent.length > 0 ? absent.join(", ") : "Cobertura completa del grupo ✓"}
                </p>
              </div>
            );
          })}
        </div>

        {missingLabs.length > 0 && (
          <div className="mt-3 rounded-xl bg-white p-3 text-xs text-slate-800 ring-1 ring-amber-300">
            <strong className="text-amber-950">Datos clínicos complementarios recomendados para afinar tus puntajes:</strong>{" "}
            {missingLabs.join(" · ")}. Puedes agregarlos arriba en el panel <em>«Datos Clínicos Complementarios»</em>.
          </div>
        )}
      </section>

      {/* Section 3: Transparent Scientific Evidence Catalog (7 Verified Knowledge Tables) */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
          <Database className="h-5 w-5 text-teal-600" />
          3. Catálogo Abierto de Evidencia Científica del Cubo (7 tablas auditables)
        </h3>
        <p className="mt-1 text-xs text-slate-600">
          El Cubo no usa cajas negras: cada conclusión se basa en reglas deterministas públicas verificadas por huella criptográfica.
        </p>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {CUBE_EVIDENCE_CATALOG.map((item) => (
            <div
              key={item.id}
              className="rounded-2xl border border-slate-200 bg-gradient-to-br from-white to-slate-50/80 p-3.5 text-xs space-y-1.5"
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
