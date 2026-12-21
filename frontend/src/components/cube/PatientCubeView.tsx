"use client";

import { useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BookOpen,
  CalendarPlus,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardCopy,
  Clock,
  EyeOff,
  GraduationCap,
  HeartHandshake,
  HelpCircle,
  Lock,
  MessageCircleQuestion,
  Pill,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  XCircle,
} from "lucide-react";
import {
  buildDiscreetIcsEvent,
  OTC_PHARMACY_GUARDRAILS,
  type CubeSliceResponse,
  type OtcCounterCheckItem,
} from "@/lib/cube";

interface PatientCubeViewProps {
  response: CubeSliceResponse;
  caregiverMode?: boolean;
  onOpenTutorial?: () => void;
  onOpenEvidenceTab?: () => void;
  onOpenPolygenicTab?: () => void;
  onInspectFeatureEvidence?: (geneOrDomain: string) => void;
}

interface PatientIconArray {
  grid_size: string;
  total_people: number;
  risk_dots_current: number;
  people_without_event_current: number;
  risk_dots_with_active_prevention: number;
  prevented_per_100: number;
  prevented_in_denominator: number;
  uncertainty_ci_90_pct?: number[] | null;
  caption_plain_es: string;
}

interface DrugFamilyEffect {
  familia: string;
  ejemplos_conocidos: string;
  estado_corto: string;
  tono: "alerta" | "precaucion" | "informativo" | "seguro" | string;
  efecto_y_alternativa: string;
}

interface PatientSpeedSummary {
  etiqueta_clara: string;
  explicacion_directa: string;
  ref_tecnica_pequena?: string;
}

interface PatientCardItem {
  cell_id: string;
  titulo: string;
  codigo_tecnico?: string;
  nivel_alerta: string;
  epistemic_state: string;
  prov_subtype: string;
  credibilidad_tier: number;
  credibilidad_banda: string;
  credibilidad_resumen: string;
  requiere_escudo_antipanico: boolean;
  agencia_primero_eppm: string;
  por_que_importa_mecanismo?: string;
  resumen_velocidad_tu_caso?: PatientSpeedSummary | null;
  medicamentos_afectados_detalle?: DrugFamilyEffect[];
  pregunta_sugerida_medico?: string;
  que_si_significa: string;
  que_no_significa: string;
  relevancia_hoy_vs_futuro: string;
  frecuencia_natural_100?: string | null;
  icon_array_10x10?: PatientIconArray | null;
  fuentes_evidencia?: string[];
  siguiente_examen: {
    modalidad: string;
    titulo: string;
    ref_tecnica?: string;
    urgencia: string;
    costo_orientativo?: string;
    tat?: string;
    por_que: string;
    que_no_pedir: string[];
  };
  acciones_dia_a_dia: {
    capa: string;
    reduccion_relativa_pct?: number | null;
    reduccion_absoluta_eventos?: number | null;
    nnt_texto?: string | null;
    habitos_concretos: string[];
    regla_no_sustitucion: string;
    senales_alarma_urgencias: string[];
  };
}

function drugEffectToneBadge(tono: string): string {
  if (tono === "alerta") return "bg-rose-100 text-rose-900 ring-1 ring-rose-300";
  if (tono === "precaucion") return "bg-amber-100 text-amber-950 ring-1 ring-amber-300";
  if (tono === "seguro") return "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300";
  return "bg-sky-100 text-sky-950 ring-1 ring-sky-300";
}

function downloadIcs(filename: string, content: string) {
  const blob = new Blob([content], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function plainConfidenceBadge(tier: number): { label: string; cls: string; tinyTech: string } {
  if (tier === 1) {
    return {
      label: "Confirmado en laboratorio médico",
      cls: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
      tinyTech: "Nivel 1 · CLIA/DDI",
    };
  }
  if (tier === 2) {
    return {
      label: "Alta concordancia · Pendiente confirmación clínica",
      cls: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
      tinyTech: "Nivel 2 · Orientativo",
    };
  }
  if (tier === 4) {
    return {
      label: "Baja certeza en prueba casera (alta probabilidad de falsa alarma)",
      cls: "bg-orange-100 text-orange-950 ring-1 ring-orange-300",
      tinyTech: "Nivel 4 · Requiere confirmación",
    };
  }
  return {
    label: "Resultado condicional · Conviene complementar con análisis",
    cls: "bg-violet-100 text-violet-950 ring-1 ring-violet-300",
    tinyTech: `Nivel ${tier}`,
  };
}

function DualIpdasIconArray({ data }: { data: PatientIconArray }) {
  const scaleTo100 = data.total_people === 1000 ? 0.1 : 1;
  const residualDots = Math.max(
    1,
    Math.min(99, Math.round(data.risk_dots_with_active_prevention * scaleTo100)),
  );
  const preventedDots = Math.max(
    0,
    Math.min(100 - residualDots, Math.round(data.prevented_in_denominator * scaleTo100)),
  );

  return (
    <div className="rounded-2xl border border-cyan-200 bg-gradient-to-br from-cyan-50/70 to-white p-4">
      <div className="flex flex-col gap-3.5 sm:flex-row sm:items-center">
        <div
          className="grid shrink-0 grid-cols-10 gap-1.5 rounded-xl bg-white p-2.5 shadow-2xs ring-1 ring-cyan-200"
          role="img"
          aria-label={data.caption_plain_es}
        >
          {Array.from({ length: 100 }).map((_, idx) => {
            let color = "bg-slate-200";
            if (idx < residualDots) color = "bg-orange-500";
            else if (idx < residualDots + preventedDots) color = "bg-emerald-500";
            return <span key={idx} className={`h-2.5 w-2.5 rounded-full ${color}`} />;
          })}
        </div>
        <div className="space-y-1.5 text-xs text-slate-700">
          <p className="text-sm font-bold text-slate-900">{data.caption_plain_es}</p>
          {data.uncertainty_ci_90_pct && data.uncertainty_ci_90_pct.length === 2 && (
            <p className="text-xs text-slate-600">
              Margen honesto de estimación: entre <strong>{data.uncertainty_ci_90_pct[0]} %</strong> y{" "}
              <strong>{data.uncertainty_ci_90_pct[1]} %</strong>{" "}
              <span className="text-[10px] text-slate-400">(IC 90 % CalPred)</span>.
            </p>
          )}
          <div className="flex flex-wrap gap-3 pt-1 text-[11px] font-semibold">
            <span className="inline-flex items-center gap-1.5 text-slate-700">
              <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
              NO presentan el problema ({data.people_without_event_current}/{data.total_people})
            </span>
            <span className="inline-flex items-center gap-1.5 text-emerald-800">
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
              Evitados con prevención activa ({data.prevented_in_denominator}/{data.total_people})
            </span>
            <span className="inline-flex items-center gap-1.5 text-orange-800">
              <span className="h-2.5 w-2.5 rounded-full bg-orange-500" />
              Riesgo que requiere vigilancia ({data.risk_dots_with_active_prevention}/{data.total_people})
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function PatientCubeView({
  response,
  caregiverMode = false,
  onOpenTutorial,
  onOpenEvidenceTab,
  onOpenPolygenicTab,
  onInspectFeatureEvidence,
}: PatientCubeViewProps) {
  const [calmMode, setCalmMode] = useState(true);
  const [unlockedShields, setUnlockedShields] = useState<Record<string, boolean>>({});
  const [openDrawer, setOpenDrawer] = useState<"blind" | "noise" | "vus" | "vault" | null>(null);
  const [selectedOtcId, setSelectedOtcId] = useState<string>("clopidogrel_heart");
  const [otcQuery, setOtcQuery] = useState("");
  const [ifCue, setIfCue] = useState("Cuando vaya a la farmacia o me entreguen una receta nueva");
  const [thenHabit, setThenHabit] = useState(
    "revisaré mi lista de antecedentes genéticos antes de comprar o tomar el medicamento",
  );
  const [planSaved, setPlanSaved] = useState(false);
  const [copiedHistory, setCopiedHistory] = useState(false);
  const [copiedScriptId, setCopiedScriptId] = useState<string | null>(null);

  const view = response.rendered_view as Record<string, unknown>;
  const cards = useMemo(
    () => (view.tarjetas_accionables as PatientCardItem[] | undefined) || [],
    [view.tarjetas_accionables],
  );
  const plainHardStops =
    (view.alertas_urgentes_hoy as string[] | undefined) || response.active_hard_stops;
  const plainOverrides =
    (view.overrides_bioquimicos as string[] | undefined) || response.orthogonal_overrides;
  const blindDrawer = (view.cajon_puntos_ciegos as { total: number; nota: string; items: Array<Record<string, unknown>> } | undefined) || {
    total: 0,
    nota: "",
    items: [],
  };
  const noiseDrawer = (view.cajon_ruido_descartado as { total: number; nota: string; items: Array<Record<string, unknown>> } | undefined) || {
    total: 0,
    nota: "",
    items: [],
  };
  const vusDrawer = (view.cajon_vus_en_pausa as { total: number; nota: string; items: Array<Record<string, unknown>> } | undefined) || {
    total: 0,
    nota: "",
    items: [],
  };
  const vaultDrawer = (view.boveda_condicional as Array<Record<string, unknown>> | undefined) || [];
  const caregiverChecklist = (view.lista_cuidador as string[] | undefined) || [];
  const historyAndQuestions = (view.antecedentes_y_preguntas_medico as {
    confirmados_para_anexar?: string[];
    pendientes_de_confirmar?: string[];
    preguntas_clave_consulta?: Array<{ tema: string; pregunta: string; prioridad: string }>;
  } | undefined) || {};

  type OtcLiveStatus =
    | "ACTIVE_CONFIRMED"
    | "ACTIVE_PROVISIONAL"
    | "BLIND_SPOT"
    | "NEGATIVE_CONFIRMED"
    | "NOT_IN_TEST";

  const isDtcPlatform = useMemo(
    () =>
      response.cells.some((c) =>
        c.coordinates.d1_assay_credibility.startsWith("DTC_ARRAY_RAW|"),
      ),
    [response.cells],
  );

  const otcEvaluations = useMemo(() => {
    const cellByGene = new Map(
      response.cells.map((c) => [c.gene_or_domain.toUpperCase(), c]),
    );
    const cardByGene = new Map(
      cards.map((c) => [(c.codigo_tecnico || "").toUpperCase(), c]),
    );

    const evaluateItem = (item: OtcCounterCheckItem) => {
      const matchedCells = item.triggerGenes
        .map((g) => cellByGene.get(g.toUpperCase()))
        .filter((c): c is NonNullable<typeof c> => Boolean(c));

      const confirmed = matchedCells.find(
        (c) =>
          c.credibility_verdict.epistemic_state === "ACTIONABLE_CONFIRMED" ||
          c.credibility_verdict.epistemic_state === "MODIFIER_CALIBRATED",
      );
      if (confirmed) {
        const mc = cardByGene.get(confirmed.gene_or_domain.toUpperCase());
        return {
          item,
          status: "ACTIVE_CONFIRMED" as OtcLiveStatus,
          matchedGene: confirmed.gene_or_domain,
          whatCameOut:
            mc?.resumen_velocidad_tu_caso?.etiqueta_clara
              ? `${mc.titulo} — ${mc.resumen_velocidad_tu_caso.etiqueta_clara} (confirmado en laboratorio médico).`
              : `${mc?.titulo || confirmed.gene_or_domain} confirmado en tu estudio.`,
        };
      }

      const provisional = matchedCells.find(
        (c) =>
          c.credibility_verdict.epistemic_state === "ACTIONABLE_PROVISIONAL_CONFIRM",
      );
      if (provisional) {
        const mc = cardByGene.get(provisional.gene_or_domain.toUpperCase());
        return {
          item,
          status: "ACTIVE_PROVISIONAL" as OtcLiveStatus,
          matchedGene: provisional.gene_or_domain,
          whatCameOut:
            mc?.resumen_velocidad_tu_caso?.etiqueta_clara
              ? `${mc.titulo} — ${mc.resumen_velocidad_tu_caso.etiqueta_clara} (señal orientativa: confirmar en laboratorio médico).`
              : `${mc?.titulo || provisional.gene_or_domain} detectado de forma orientativa (pendiente confirmar en laboratorio médico).`,
        };
      }

      const blind = matchedCells.find(
        (c) =>
          c.credibility_verdict.epistemic_state === "INDETERMINATE_BLIND_SPOT",
      );
      if (blind || (item.dtcBlindSpot && isDtcPlatform && matchedCells.length === 0)) {
        return {
          item,
          status: "BLIND_SPOT" as OtcLiveStatus,
          matchedGene: blind?.gene_or_domain || item.triggerGenes[0],
          whatCameOut:
            "Tu prueba actual no logra leer estos genes (punto ciego técnico). No significa ni alerta ni luz verde especial.",
        };
      }

      const negative = matchedCells.find(
        (c) => c.credibility_verdict.epistemic_state === "NEGATIVE_COMPLETE",
      );
      if (negative) {
        return {
          item,
          status: "NEGATIVE_CONFIRMED" as OtcLiveStatus,
          matchedGene: negative.gene_or_domain,
          whatCameOut:
            "Evaluado en laboratorio médico acreditado sin variantes de riesgo detectadas.",
        };
      }

      return {
        item,
        status: "NOT_IN_TEST" as OtcLiveStatus,
        matchedGene: null,
        whatCameOut:
          "En los datos analizados hoy NO apareció ningún hallazgo alterado para esta categoría.",
      };
    };

    return OTC_PHARMACY_GUARDRAILS.map(evaluateItem);
  }, [cards, isDtcPlatform, response.cells]);

  const activeOtcMatches = useMemo(
    () =>
      otcEvaluations.filter(
        (e) => e.status === "ACTIVE_CONFIRMED" || e.status === "ACTIVE_PROVISIONAL",
      ),
    [otcEvaluations],
  );

  const blindOtcItems = useMemo(
    () => otcEvaluations.filter((e) => e.status === "BLIND_SPOT"),
    [otcEvaluations],
  );

  const filteredOtcEvaluations = useMemo(() => {
    const q = otcQuery.trim().toLowerCase();
    const list = otcEvaluations.filter(({ item }) => {
      if (!q) return true;
      return (
        item.categoryLabel.toLowerCase().includes(q) ||
        item.examples.toLowerCase().includes(q) ||
        item.headline.toLowerCase().includes(q) ||
        item.plainMeaning.toLowerCase().includes(q) ||
        item.triggerGenes.some((g) => g.toLowerCase().includes(q))
      );
    });
    const rank = (s: OtcLiveStatus) =>
      s === "ACTIVE_CONFIRMED"
        ? 0
        : s === "ACTIVE_PROVISIONAL"
          ? 1
          : s === "BLIND_SPOT"
            ? 2
            : s === "NEGATIVE_CONFIRMED"
              ? 3
              : 4;
    return [...list].sort((a, b) => rank(a.status) - rank(b.status));
  }, [otcEvaluations, otcQuery]);

  const selectedOtcEval =
    filteredOtcEvaluations.find((e) => e.item.id === selectedOtcId) ||
    filteredOtcEvaluations[0] ||
    otcEvaluations[0];

  const copyPharmacyScript = async (id: string, script: string) => {
    try {
      await navigator.clipboard.writeText(script);
      setCopiedScriptId(id);
      setTimeout(() => setCopiedScriptId((curr) => (curr === id ? null : curr)), 2200);
    } catch {
      // ignore clipboard errors
    }
  };

  const visibleCards = calmMode ? cards.slice(0, 4) : cards;
  const firstHabitSuggestion =
    cards.flatMap((c) => c.acciones_dia_a_dia.habitos_concretos)[0] ||
    "Caminar a paso rápido 30 minutos 5 veces por semana + 2 días de fuerza";
  const firstCheckup = cards.find((c) => c.siguiente_examen.modalidad !== "none");

  const copyGeneticHistoryText = async () => {
    const lines = [
      "ANTECEDENTES GENÉTICOS PARA CONSULTA MÉDICA (sin datos personales)",
      "",
      "1. Hallazgos confirmados o calibrados:",
      ...(historyAndQuestions.confirmados_para_anexar?.length
        ? historyAndQuestions.confirmados_para_anexar.map((x) => `- ${x}`)
        : ["- Ninguno confirmado en laboratorio médico aún."]),
      "",
      "2. Señales orientativas pendientes de confirmar en laboratorio clínico:",
      ...(historyAndQuestions.pendientes_de_confirmar?.length
        ? historyAndQuestions.pendientes_de_confirmar.map((x) => `- ${x}`)
        : ["- Ninguna pendiente."]),
      "",
      "3. Preguntas clave para revisar en consulta:",
      ...(historyAndQuestions.preguntas_clave_consulta?.length
        ? historyAndQuestions.preguntas_clave_consulta.map((q) => `- [${q.prioridad}] ${q.pregunta}`)
        : ["- Confirmar calendario de chequeos preventivos por edad y antecedentes."]),
    ];
    try {
      await navigator.clipboard.writeText(lines.join("\n"));
      setCopiedHistory(true);
      setTimeout(() => setCopiedHistory(false), 2400);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="space-y-5">
      {/* Vivid, Warm Patient Hero Banner */}
      <div className="rounded-3xl bg-gradient-to-r from-teal-600 via-emerald-600 to-cyan-600 p-5 text-white shadow-md">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-0.5 text-xs font-extrabold backdrop-blur-xs">
                {caregiverMode ? (
                  <>
                    <HeartHandshake className="h-3.5 w-3.5" /> Vista para Cuidador/a
                  </>
                ) : (
                  <>
                    <ShieldCheck className="h-3.5 w-3.5" /> Tu Resumen Claro de Salud
                  </>
                )}
              </span>
              {onOpenTutorial && (
                <button
                  type="button"
                  onClick={onOpenTutorial}
                  className="inline-flex items-center gap-1 rounded-full bg-amber-300/95 px-3 py-0.5 text-xs font-extrabold text-slate-950 shadow-2xs transition hover:bg-amber-200"
                >
                  <GraduationCap className="h-3.5 w-3.5" />
                  ¿Cómo leer estos datos? (Tutorial)
                </button>
              )}
              {onOpenPolygenicTab && (
                <button
                  type="button"
                  onClick={onOpenPolygenicTab}
                  className="inline-flex items-center gap-1 rounded-full bg-white/20 px-3 py-0.5 text-xs font-bold text-white transition hover:bg-white/30"
                >
                  <Activity className="h-3.5 w-3.5" />
                  ¿Qué es el Riesgo Poligénico?
                </button>
              )}
              {onOpenEvidenceTab && (
                <button
                  type="button"
                  onClick={onOpenEvidenceTab}
                  className="inline-flex items-center gap-1 rounded-full bg-white/20 px-3 py-0.5 text-xs font-bold text-white transition hover:bg-white/30"
                >
                  <BookOpen className="h-3.5 w-3.5" />
                  Ver qué se comparó y evidencia
                </button>
              )}
            </div>
            <h2 className="text-lg font-extrabold leading-snug sm:text-xl">
              {String(view.titular_principal || "Tu resumen claro y accionable")}
            </h2>
          </div>

          <button
            type="button"
            onClick={() => setCalmMode((prev) => !prev)}
            aria-pressed={calmMode}
            className={`inline-flex shrink-0 items-center gap-1.5 rounded-2xl px-3.5 py-2 text-xs font-extrabold shadow-xs transition ${
              calmMode
                ? "bg-white text-teal-900 hover:bg-teal-50"
                : "bg-slate-900/40 text-white ring-1 ring-white/40 hover:bg-slate-900/60"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            {calmMode ? "Modo Calma: Solo lo esencial" : "Mostrando todos los detalles"}
          </button>
        </div>

        {/* Active Urgent Medication / Safety Alerts */}
        {plainHardStops.length > 0 && (
          <div className="mt-4 rounded-2xl border-2 border-rose-200 bg-rose-50 p-4 text-sm text-rose-950 shadow-xs">
            <div className="flex items-center gap-2 font-extrabold text-rose-900">
              <ShieldAlert className="h-5 w-5 shrink-0 text-rose-600" />
              Revisión prioritaria hoy — conversa esto con tu médico antes de iniciar o cambiar
            </div>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs font-semibold text-rose-900">
              {plainHardStops.map((hs, i) => (
                <li key={i}>{hs}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Direct Clinical / Lab Overrides */}
        {plainOverrides.length > 0 && (
          <div className="mt-3 rounded-2xl bg-white/95 p-3.5 text-xs text-indigo-950 shadow-2xs">
            <p className="font-extrabold text-indigo-900">
              Ajuste importante en tus exámenes de sangre (no requiere otro examen de ADN):
            </p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4 font-medium">
              {plainOverrides.map((ov, i) => (
                <li key={i}>{ov}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Caregiver Checklist */}
        {caregiverMode && caregiverChecklist.length > 0 && (
          <div className="mt-3 rounded-2xl bg-amber-50 p-3.5 text-xs text-amber-950">
            <p className="font-extrabold">Lista rápida para el cuidador/a:</p>
            <ul className="mt-1 space-y-1">
              {caregiverChecklist.map((item, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Actionable Cards with Plain-Spanish "WHY IT MATTERS" Mechanism */}
      <div className="space-y-4">
        {visibleCards.map((card) => {
          const isShieldLocked = card.requiere_escudo_antipanico && !unlockedShields[card.cell_id];
          const conf = plainConfidenceBadge(card.credibilidad_tier);

          if (isShieldLocked) {
            return (
              <div
                key={card.cell_id}
                className="rounded-3xl border-2 border-orange-300 bg-gradient-to-br from-orange-50 via-amber-50 to-white p-5 shadow-sm"
              >
                <div className="flex items-start gap-3">
                  <AlertTriangle className="mt-0.5 h-7 w-7 shrink-0 text-orange-600" />
                  <div className="space-y-2.5">
                    <span className="inline-block rounded-full bg-orange-200 px-3 py-0.5 text-xs font-extrabold text-orange-950">
                      Respira primero · Escudo contra falsas alarmas
                    </span>
                    <h3 className="text-base font-extrabold text-slate-900">
                      Alerta rara en prueba casera ({card.titulo}): 84 a 96 de cada 100 veces es un error técnico del chip
                    </h3>
                    <p className="text-sm leading-relaxed text-slate-800">
                      Estudios médicos independientes (<em>British Medical Journal 2021</em>) demostraron que casi todas las alertas raras de cáncer o corazón en pruebas comerciales caseras son <strong>falsos positivos</strong>. Esto <strong>NO</strong> es un diagnóstico y jamás justifica cirugías ni alarmas definitivas hasta confirmarlo en un laboratorio médico acreditado.
                    </p>
                    <p className="rounded-xl bg-white p-3 text-xs font-bold text-slate-800 ring-1 ring-orange-200">
                      Siguiente paso exacto para tu consulta: <strong>{card.siguiente_examen.titulo}</strong>{" "}
                      {card.siguiente_examen.tat ? `(demora habitual: ${card.siguiente_examen.tat})` : ""}.
                    </p>
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          setUnlockedShields((prev) => ({ ...prev, [card.cell_id]: true }))
                        }
                        className="inline-flex items-center gap-1.5 rounded-2xl bg-orange-600 px-4 py-2.5 text-xs font-extrabold text-white shadow-xs transition hover:bg-orange-700"
                      >
                        Entiendo que NO es un diagnóstico — ver explicación completa y paso confirmatorio
                      </button>
                      {onInspectFeatureEvidence && (
                        <button
                          type="button"
                          onClick={() =>
                            onInspectFeatureEvidence(card.codigo_tecnico || card.titulo)
                          }
                          className="inline-flex items-center gap-1.5 rounded-2xl bg-white px-3.5 py-2.5 text-xs font-extrabold text-indigo-900 ring-1 ring-indigo-200 transition hover:bg-indigo-50"
                        >
                          <BookOpen className="h-3.5 w-3.5" />
                          Ver evidencia y jerarquía →
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          }

          return (
            <article
              key={card.cell_id}
              className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm"
            >
              {/* Vivid Accent Top Bar */}
              <div
                className={`h-1.5 w-full ${
                  card.nivel_alerta === "TIER_0_STAT"
                    ? "bg-gradient-to-r from-rose-500 to-orange-500"
                    : card.nivel_alerta === "TIER_1_SHORT_TERM"
                      ? "bg-gradient-to-r from-amber-500 to-teal-500"
                      : "bg-gradient-to-r from-teal-500 to-emerald-500"
                }`}
              />

              <div className="p-4 sm:p-5 space-y-4">
                {/* Plain Title + Confidence Badge + Tiny Technical Tag */}
                <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-3">
                  <div>
                    <h3 className="text-base font-extrabold text-slate-900 sm:text-lg">
                      {card.titulo}
                    </h3>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${conf.cls}`}>
                        {conf.label}
                      </span>
                      <span className="text-[10px] font-semibold text-slate-400">
                        Ref. médica: {card.codigo_tecnico || card.titulo} · {conf.tinyTech}
                      </span>
                    </div>
                  </div>
                  <span className="rounded-xl bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-900 ring-1 ring-emerald-200">
                    {card.agencia_primero_eppm}
                  </span>
                </div>

                {/* Crystal-Clear Biological Mechanism + Personal Speed & Per-Drug-Family Breakdown */}
                {(card.resumen_velocidad_tu_caso || card.por_que_importa_mecanismo) && (
                  <div className="space-y-3 rounded-2xl border border-sky-200 bg-gradient-to-r from-sky-50 to-indigo-50/60 p-4 text-sm text-slate-800">
                    {card.resumen_velocidad_tu_caso && (
                      <div className="rounded-xl bg-white p-3.5 shadow-2xs ring-1 ring-sky-200">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-100 px-3 py-0.5 text-xs font-extrabold text-indigo-950">
                            <Sparkles className="h-3.5 w-3.5 text-indigo-600" />
                            Tu resultado concreto: {card.resumen_velocidad_tu_caso.etiqueta_clara}
                          </span>
                          {card.resumen_velocidad_tu_caso.ref_tecnica_pequena && (
                            <span className="text-[10px] font-semibold text-slate-400">
                              Ref. médica: {card.resumen_velocidad_tu_caso.ref_tecnica_pequena}
                            </span>
                          )}
                        </div>
                        <p className="mt-2 text-sm font-medium leading-relaxed text-slate-900">
                          {card.resumen_velocidad_tu_caso.explicacion_directa}
                        </p>
                      </div>
                    )}

                    {card.por_que_importa_mecanismo && (
                      <div>
                        <p className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-sky-900">
                          <HelpCircle className="h-4 w-4 text-sky-600" />
                          ¿Cómo funciona esto en tu cuerpo?
                        </p>
                        <p className="mt-1 text-xs leading-relaxed text-slate-700 sm:text-sm">
                          {card.por_que_importa_mecanismo}
                        </p>
                      </div>
                    )}

                    {card.medicamentos_afectados_detalle &&
                      card.medicamentos_afectados_detalle.length > 0 && (
                        <div className="space-y-2 pt-1">
                          <p className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-indigo-950">
                            <Pill className="h-4 w-4 text-indigo-600" />
                            Medicamentos conocidos afectados y qué ocurre con cada familia en tu cuerpo
                          </p>
                          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                            {card.medicamentos_afectados_detalle.map((med, idx) => (
                              <div
                                key={idx}
                                className="flex flex-col justify-between rounded-xl bg-white p-3 text-xs shadow-2xs ring-1 ring-slate-200"
                              >
                                <div>
                                  <span
                                    className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${drugEffectToneBadge(med.tono)}`}
                                  >
                                    {med.estado_corto}
                                  </span>
                                  <p className="mt-2 font-extrabold text-slate-900">
                                    {med.familia}
                                  </p>
                                  <p className="mt-1 rounded-lg bg-slate-50 px-2 py-1 text-[11px] font-bold text-teal-900">
                                    Ejemplos conocidos: {med.ejemplos_conocidos}
                                  </p>
                                  <p className="mt-1.5 leading-relaxed text-slate-700">
                                    {med.efecto_y_alternativa}
                                  </p>
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                  </div>
                )}

                {/* Dual Column: What YES / What NO */}
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-2xl bg-teal-50/70 p-3.5 ring-1 ring-teal-200">
                    <p className="text-xs font-extrabold uppercase tracking-wide text-teal-900">
                      Qué SÍ significa para ti hoy
                    </p>
                    <p className="mt-1 text-sm leading-relaxed text-slate-800">
                      {card.que_si_significa}
                    </p>
                    <p className="mt-2 text-xs font-bold text-teal-900">
                      Cuándo importa: {card.relevancia_hoy_vs_futuro}
                    </p>
                  </div>
                  <div className="rounded-2xl bg-slate-50 p-3.5 ring-1 ring-slate-200">
                    <p className="text-xs font-extrabold uppercase tracking-wide text-slate-700">
                      Qué NO significa (para tu tranquilidad)
                    </p>
                    <p className="mt-1 text-sm leading-relaxed text-slate-700">
                      {card.que_no_significa}
                    </p>
                  </div>
                </div>

                {/* IPDAS Dual Icon Array */}
                {card.icon_array_10x10 && <DualIpdasIconArray data={card.icon_array_10x10} />}

                {/* Next Exact Exam + Discreet .ics */}
                {card.siguiente_examen.modalidad !== "none" && (
                  <div className="rounded-2xl border border-amber-300 bg-amber-50/80 p-3.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-sm font-extrabold text-amber-950">
                          Próximo examen sugerido: {card.siguiente_examen.titulo}
                        </p>
                        {card.siguiente_examen.ref_tecnica && (
                          <p className="text-[10px] font-semibold text-amber-800/80">
                            Ref. médica para tu doctor: {card.siguiente_examen.ref_tecnica}
                            {card.siguiente_examen.tat ? ` · Demora habitual: ${card.siguiente_examen.tat}` : ""}
                          </p>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() =>
                          downloadIcs(
                            `recordatorio-control-${(card.codigo_tecnico || "salud").toLowerCase()}.ics`,
                            buildDiscreetIcsEvent({
                              titleDiscreet: "Control preventivo de salud — llevar resumen",
                              description: `Consultar en visita médica sobre: ${card.siguiente_examen.titulo}.`,
                              daysFromNow: card.siguiente_examen.urgencia === "STAT_24_72H" ? 2 : 14,
                            }),
                          )
                        }
                        className="inline-flex items-center gap-1 rounded-xl bg-white px-3 py-1.5 text-xs font-bold text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                      >
                        <CalendarPlus className="h-3.5 w-3.5" />
                        Agendar recordatorio discreto
                      </button>
                    </div>
                    <p className="mt-1 text-slate-800">{card.siguiente_examen.por_que}</p>
                    {card.siguiente_examen.que_no_pedir.length > 0 && (
                      <p className="mt-1.5 font-bold text-rose-900">
                        Evitar gasto inútil: {card.siguiente_examen.que_no_pedir[0]}
                      </p>
                    )}
                  </div>
                )}

                {/* Quantified Daily Modifiable Habits */}
                <div className="rounded-2xl border border-emerald-200 bg-gradient-to-br from-emerald-50/80 to-white p-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-extrabold text-emerald-950">
                      Hábitos cotidianos que SÍ reducen el riesgo
                    </p>
                    {card.acciones_dia_a_dia.nnt_texto && (
                      <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-900">
                        {card.acciones_dia_a_dia.nnt_texto}
                      </span>
                    )}
                  </div>
                  <ul className="mt-2 space-y-1.5 text-slate-800">
                    {card.acciones_dia_a_dia.habitos_concretos
                      .slice(0, calmMode ? 3 : 6)
                      .map((h, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                          <span>{h}</span>
                        </li>
                      ))}
                  </ul>
                  <p className="mt-2.5 border-t border-emerald-200/70 pt-2 text-[11px] font-semibold text-emerald-950">
                    Importante: {card.acciones_dia_a_dia.regla_no_sustitucion}
                  </p>
                  {card.acciones_dia_a_dia.senales_alarma_urgencias.length > 0 && (
                    <p className="mt-1.5 text-[11px] font-bold text-rose-800">
                      Cuándo acudir a urgencias:{" "}
                      {card.acciones_dia_a_dia.senales_alarma_urgencias.join(" · ")}
                    </p>
                  )}
                </div>

                {/* Transparent Evidence Footer + 1-Click Feature-X Dossier Link */}
                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
                  <p className="text-[10px] font-medium text-slate-400">
                    {card.fuentes_evidencia && card.fuentes_evidencia.length > 0
                      ? `Respaldo científico: ${card.fuentes_evidencia.join(" · ")}`
                      : "Regla verificada en las 7 tablas científicas del Cubo"}
                  </p>
                  {onInspectFeatureEvidence && (
                    <button
                      type="button"
                      onClick={() => onInspectFeatureEvidence(card.codigo_tecnico || card.titulo)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-50 px-3 py-1.5 text-[11px] font-extrabold text-indigo-900 ring-1 ring-indigo-200 transition hover:bg-indigo-100"
                    >
                      <BookOpen className="h-3.5 w-3.5 text-indigo-600" />
                      Ver evidencia y jerarquía de esta característica →
                    </button>
                  )}
                </div>
              </div>
            </article>
          );
        })}

        {calmMode && cards.length > 4 && (
          <button
            type="button"
            onClick={() => setCalmMode(false)}
            className="w-full rounded-2xl border border-teal-200 bg-white py-2.5 text-xs font-extrabold text-teal-800 hover:bg-teal-50"
          >
            Ver las {cards.length - 4} tarjetas adicionales
          </button>
        )}
      </div>

      {/* NEW MODULE: My Genetic Medical History + Questions to Ask My Doctor */}
      <section className="rounded-3xl border-2 border-indigo-200 bg-gradient-to-br from-indigo-50/70 via-white to-violet-50/60 p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-2.5">
            <div className="rounded-2xl bg-indigo-600 p-2 text-white">
              <Stethoscope className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-extrabold text-slate-900">
                Qué anexar a tus Antecedentes Genéticos y qué preguntarle a tu Médico
              </h3>
              <p className="text-xs text-slate-600">
                Cuando en consulta o urgencias te pregunten <em>«¿tiene alergias o antecedentes importantes?»</em>, lleva o copia este resumen claro.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={copyGeneticHistoryText}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-extrabold text-white shadow-xs hover:bg-indigo-700"
          >
            {copiedHistory ? <Check className="h-3.5 w-3.5" /> : <ClipboardCopy className="h-3.5 w-3.5" />}
            {copiedHistory ? "Antecedentes copiados ✓" : "Copiar para mi historia médica"}
          </button>
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <div className="rounded-2xl bg-white p-4 ring-1 ring-indigo-200/80 text-xs space-y-2">
            <p className="font-extrabold text-indigo-950">
              Para dictar o anexar a tus antecedentes clínicos:
            </p>
            {(historyAndQuestions.confirmados_para_anexar?.length ?? 0) > 0 && (
              <div>
                <span className="inline-block rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-900">
                  Confirmados / Calibrados
                </span>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-800">
                  {historyAndQuestions.confirmados_para_anexar!.map((line, i) => (
                    <li key={i}>{line}</li>
                  ))}
                </ul>
              </div>
            )}
            {(historyAndQuestions.pendientes_de_confirmar?.length ?? 0) > 0 && (
              <div>
                <span className="inline-block rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold text-amber-950">
                  Orientativos — Pendientes de laboratorio clínico
                </span>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-700">
                  {historyAndQuestions.pendientes_de_confirmar!.map((line, i) => (
                    <li key={i}>{line}</li>
                  ))}
                </ul>
              </div>
            )}
            {!(historyAndQuestions.confirmados_para_anexar?.length || historyAndQuestions.pendientes_de_confirmar?.length) && (
              <p className="text-slate-600">
                Sin antecedentes genéticos accionables activos hoy; lleva tus puntos ciegos si hay historia familiar.
              </p>
            )}
          </div>

          <div className="rounded-2xl bg-white p-4 ring-1 ring-violet-200/80 text-xs space-y-2">
            <p className="flex items-center gap-1.5 font-extrabold text-violet-950">
              <MessageCircleQuestion className="h-4 w-4 text-violet-600" />
              Preguntas listas para hacerle a tu Doctor en consulta:
            </p>
            {(historyAndQuestions.preguntas_clave_consulta?.length ?? 0) > 0 ? (
              <ul className="space-y-2">
                {historyAndQuestions.preguntas_clave_consulta!.map((q, i) => (
                  <li key={i} className="rounded-xl bg-violet-50/70 p-2.5 text-slate-800 ring-1 ring-violet-100">
                    <span className="text-[10px] font-extrabold uppercase text-violet-800">
                      {q.prioridad} · {q.tema}
                    </span>
                    <p className="mt-0.5 font-medium italic">“{q.pregunta}”</p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-slate-600">
                “Doctor, con mi edad y antecedentes familiares, ¿qué exámenes preventivos básicos corresponden este año?”
              </p>
            )}
          </div>
        </div>
      </section>

      {/* REDESIGNED Pharmacy & Doctor Action Module: Unmistakable "What came out -> What NOT to do -> What TO do -> Copyable Script" */}
      <section className="rounded-3xl border-2 border-teal-200 bg-white p-5 shadow-sm space-y-5">
        {/* Section Header */}
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-2.5">
            <div className="rounded-2xl bg-teal-600 p-2.5 text-white shadow-2xs">
              <Pill className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-extrabold text-slate-900 sm:text-lg">
                Tu Guía Práctica para la Farmacia y el Médico: Qué SÍ y Qué NO hacer
              </h3>
              <p className="text-xs text-slate-600">
                Primero te mostramos únicamente lo que <strong>SÍ salió en tu test</strong> (para
                actuar sin dudas). Más abajo puedes consultar cualquier otro medicamento del
                botiquín.
              </p>
            </div>
          </div>
          <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-teal-50 px-3 py-1 text-xs font-extrabold text-teal-900 ring-1 ring-teal-200">
            {activeOtcMatches.length > 0
              ? `${activeOtcMatches.length} alerta(s) activa(s) en tu test`
              : "0 alertas activas en farmacia hoy"}
          </span>
        </div>

        {/* ZONE A: Always-Visible Cards ONLY for Findings That ACTUALLY Appeared in Your Test */}
        {activeOtcMatches.length > 0 ? (
          <div className="space-y-3">
            <p className="text-xs font-extrabold uppercase tracking-wide text-rose-900">
              1. Lo que SÍ salió en TU test — Llévalo a la farmacia o consulta
            </p>
            {activeOtcMatches.map(({ item, status, whatCameOut }) => {
              const isConfirmed = status === "ACTIVE_CONFIRMED";
              return (
                <div
                  key={`active-${item.id}`}
                  className={`rounded-2xl border-2 p-4 space-y-3 ${
                    isConfirmed
                      ? "border-rose-300 bg-gradient-to-br from-rose-50/80 via-white to-orange-50/40"
                      : "border-amber-300 bg-gradient-to-br from-amber-50/80 via-white to-orange-50/40"
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${
                          isConfirmed
                            ? "bg-rose-600 text-white"
                            : "bg-amber-500 text-white"
                        }`}
                      >
                        <ShieldAlert className="h-3.5 w-3.5" />
                        {isConfirmed
                          ? "SÍ salió en tu test · Confirmado en laboratorio"
                          : "SÍ salió en tu test · Orientativo (confirmar en laboratorio)"}
                      </span>
                      <h4 className="mt-1.5 text-sm font-extrabold text-slate-900 sm:text-base">
                        {item.categoryLabel}
                      </h4>
                    </div>
                    <button
                      type="button"
                      onClick={() => copyPharmacyScript(`active-${item.id}`, item.pharmacyOrDoctorScript)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-teal-700 px-3 py-1.5 text-xs font-extrabold text-white shadow-2xs hover:bg-teal-800"
                    >
                      {copiedScriptId === `active-${item.id}` ? (
                        <Check className="h-3.5 w-3.5" />
                      ) : (
                        <ClipboardCopy className="h-3.5 w-3.5" />
                      )}
                      {copiedScriptId === `active-${item.id}`
                        ? "Frase copiada ✓"
                        : "Copiar frase para médico/farmacia"}
                    </button>
                  </div>

                  {/* Step 1 & 2: What came out + What it means */}
                  <div className="grid gap-2 sm:grid-cols-2 text-xs">
                    <div className="rounded-xl bg-white p-3 ring-1 ring-slate-200">
                      <p className="text-[11px] font-extrabold uppercase tracking-wide text-indigo-900">
                        Qué salió en tu prueba
                      </p>
                      <p className="mt-1 font-semibold text-slate-900">{whatCameOut}</p>
                    </div>
                    <div className="rounded-xl bg-white p-3 ring-1 ring-slate-200">
                      <p className="text-[11px] font-extrabold uppercase tracking-wide text-sky-900">
                        Qué significa para ti
                      </p>
                      <p className="mt-1 leading-relaxed text-slate-700">{item.plainMeaning}</p>
                    </div>
                  </div>

                  <p className="text-xs text-slate-700">
                    <strong>Medicamentos conocidos incluidos:</strong> {item.examples}
                  </p>

                  {/* Step 3: Unmistakable DO NOT vs DO YES Columns */}
                  <div className="grid gap-3 md:grid-cols-2 text-xs">
                    <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-3.5">
                      <p className="flex items-center gap-1.5 font-extrabold text-rose-950">
                        <XCircle className="h-4 w-4 text-rose-600" />
                        QUÉ NO DEBES HACER
                      </p>
                      <ul className="mt-2 space-y-1.5 text-rose-950">
                        {item.doNotList.map((rule, i) => (
                          <li key={i} className="flex items-start gap-1.5 leading-relaxed">
                            <span className="mt-0.5 font-black text-rose-600">✕</span>
                            <span>{rule}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5">
                      <p className="flex items-center gap-1.5 font-extrabold text-emerald-950">
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                        QUÉ SÍ DEBES HACER (Farmacia / Consulta)
                      </p>
                      <ul className="mt-2 space-y-1.5 text-emerald-950">
                        {item.doYesList.map((rule, i) => (
                          <li key={i} className="flex items-start gap-1.5 leading-relaxed">
                            <span className="mt-0.5 font-black text-emerald-600">✓</span>
                            <span>{rule}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  {/* Step 4: Exact Script to Read or Show */}
                  <div className="rounded-xl bg-teal-950/95 p-3 text-xs text-white">
                    <p className="text-[10px] font-extrabold uppercase tracking-wide text-teal-200">
                      Qué decir exactamente en la farmacia o consulta médica:
                    </p>
                    <p className="mt-1 font-medium italic leading-relaxed">
                      “{item.pharmacyOrDoctorScript}”
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4 text-xs text-emerald-950">
            <p className="flex items-center gap-1.5 text-sm font-extrabold">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              En los datos analizados hoy NO apareció ninguna alerta activa de medicamentos
            </p>
            <p className="mt-1 leading-relaxed">
              No necesitas cambiar ningún medicamento por este apartado hoy. Revisa debajo si tu
              prueba tuvo <strong>puntos ciegos</strong> (medicamentos que tu tecnología no logra
              medir) o consulta cualquier remedio en el buscador.
            </p>
          </div>
        )}

        {/* ZONE B: Honest Blind-Spot Notice (What Your Current Test Could NOT Measure) */}
        {blindOtcItems.length > 0 && (
          <div className="rounded-2xl border border-amber-200 bg-amber-50/60 p-3.5 text-xs text-amber-950">
            <p className="flex items-center gap-1.5 font-extrabold">
              <EyeOff className="h-4 w-4 text-amber-700" />
              2. Ojo — Tu prueba actual NO pudo medir estas {blindOtcItems.length} áreas (puntos ciegos técnicos):
            </p>
            <p className="mt-1 leading-relaxed text-slate-700">
              <strong>{blindOtcItems.map((b) => b.item.categoryLabel).join(" · ")}</strong>. Que no
              salgan en el punto 1 <strong>NO significa que sean 100 % seguras ni que tengas un problema</strong>:
              tu tipo de prueba simplemente no alcanza a leer esos genes. Sigue siempre las
              indicaciones habituales de tu médico.
            </p>
          </div>
        )}

        {/* ZONE C: Searchable Medicine Checker with Unmistakable Personal Status Banner */}
        <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-4 space-y-3.5">
          <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-xs font-extrabold uppercase tracking-wide text-slate-900">
                {blindOtcItems.length > 0 ? "3." : "2."} Buscador del botiquín: consulta cualquier
                otro medicamento (15 categorías)
              </p>
              <p className="text-[11px] text-slate-600">
                Toca cualquier botón y te diremos primero si <strong>aplica o NO a tu test</strong>{" "}
                para evitar confusiones.
              </p>
            </div>
            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={otcQuery}
                onChange={(e) => setOtcQuery(e.target.value)}
                placeholder="Buscar ej. ibuprofeno, omeprazol, estatina…"
                aria-label="Buscar medicamento o producto en farmacia"
                className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 focus:border-teal-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {filteredOtcEvaluations.map(({ item, status }) => {
              const selected = selectedOtcEval.item.id === item.id;
              const isActive =
                status === "ACTIVE_CONFIRMED" || status === "ACTIVE_PROVISIONAL";
              const isBlind = status === "BLIND_SPOT";
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelectedOtcId(item.id)}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-bold transition ${
                    selected
                      ? "border-teal-700 bg-teal-700 text-white shadow-2xs"
                      : isActive
                        ? "border-rose-300 bg-rose-50 text-rose-950 hover:bg-rose-100"
                        : isBlind
                          ? "border-amber-300 bg-amber-50/70 text-amber-950 hover:bg-amber-100"
                          : "border-slate-200 bg-white text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  {isActive && (
                    <span
                      className={`h-2 w-2 rounded-full ${selected ? "bg-rose-300" : "bg-rose-600"}`}
                    />
                  )}
                  {isBlind && !isActive && (
                    <span
                      className={`h-2 w-2 rounded-full ${selected ? "bg-amber-300" : "bg-amber-500"}`}
                    />
                  )}
                  <span>{item.categoryLabel}</span>
                </button>
              );
            })}
          </div>

          {/* Personalized Detail Box for Selected Category */}
          {(() => {
            const { item, status, whatCameOut } = selectedOtcEval;
            const isActive =
              status === "ACTIVE_CONFIRMED" || status === "ACTIVE_PROVISIONAL";
            const isBlind = status === "BLIND_SPOT";
            const isNeg = status === "NEGATIVE_CONFIRMED";

            return (
              <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-3 text-xs">
                {/* Crystal-Clear Personal Verdict Header Banner */}
                {isActive ? (
                  <div className="rounded-xl border border-rose-300 bg-rose-50 p-3 text-rose-950">
                    <p className="font-extrabold">
                      ● SÍ APLICA A TU RESULTADO DE HOY — {whatCameOut}
                    </p>
                  </div>
                ) : isBlind ? (
                  <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-amber-950">
                    <p className="font-extrabold">
                      TU PRUEBA ACTUAL NO PUDO MEDIR ESTA CATEGORÍA (PUNTO CIEGO)
                    </p>
                    <p className="mt-0.5 text-[11px]">
                      No te alarmes ni asumas inmunidad: esta tecnología no logra leer estos genes.
                      Si algún día tu médico te receta uno de estos medicamentos, consulta si
                      conviene una prueba clínica rápida antes.
                    </p>
                  </div>
                ) : isNeg ? (
                  <div className="rounded-xl border border-emerald-300 bg-emerald-50 p-3 text-emerald-950">
                    <p className="font-extrabold">
                      ✓ SIN VARIANTES DE RIESGO EN TU ESTUDIO ACREDITADO
                    </p>
                    <p className="mt-0.5 text-[11px]">
                      No necesitas cambios especiales por genética en esta categoría; sigue siempre
                      las dosis e indicaciones normales de tu médico.
                    </p>
                  </div>
                ) : (
                  <div className="rounded-xl border border-sky-200 bg-sky-50 p-3 text-sky-950">
                    <p className="font-extrabold">
                      NO SALIÓ EN TU TEST DE HOY — Solo referencia educativa general
                    </p>
                    <p className="mt-0.5 text-[11px]">
                      En los datos analizados hoy <strong>NO apareció</strong> esta variante.{" "}
                      <strong>No necesitas suspender ni cambiar nada</strong> por esta alerta; la
                      ficha de abajo te muestra solo qué significa en caso de que alguna vez se
                      detecte.
                    </p>
                  </div>
                )}

                <div>
                  <p className="text-sm font-extrabold text-slate-900">{item.categoryLabel}</p>
                  <p className="mt-1 leading-relaxed text-slate-700">{item.plainMeaning}</p>
                  <p className="mt-1 text-slate-600">
                    <strong>Medicamentos incluidos:</strong> {item.examples}
                  </p>
                </div>

                {/* Clear Do NOT vs Do YES even in explorer */}
                <div className="grid gap-2.5 md:grid-cols-2">
                  <div className="rounded-xl bg-rose-50/50 p-3 ring-1 ring-rose-200/80">
                    <p className="font-extrabold text-rose-950">
                      {isActive ? "Qué NO debes hacer" : "Si alguna vez saliera positivo, qué NO hacer"}
                    </p>
                    <ul className="mt-1.5 space-y-1 text-slate-800">
                      {item.doNotList.map((r, i) => (
                        <li key={i} className="flex items-start gap-1.5">
                          <span className="font-bold text-rose-600">✕</span>
                          <span>{r}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="rounded-xl bg-emerald-50/50 p-3 ring-1 ring-emerald-200/80">
                    <p className="font-extrabold text-emerald-950">
                      {isActive ? "Qué SÍ debes hacer hoy" : "Qué preguntar al médico o farmacéutico"}
                    </p>
                    <ul className="mt-1.5 space-y-1 text-slate-800">
                      {item.doYesList.map((r, i) => (
                        <li key={i} className="flex items-start gap-1.5">
                          <span className="font-bold text-emerald-600">✓</span>
                          <span>{r}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {isActive && (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-teal-50 p-3 ring-1 ring-teal-200">
                    <p className="text-[11px] font-semibold italic text-teal-950">
                      Frase sugerida: “{item.pharmacyOrDoctorScript}”
                    </p>
                    <button
                      type="button"
                      onClick={() => copyPharmacyScript(`sel-${item.id}`, item.pharmacyOrDoctorScript)}
                      className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-teal-700 px-2.5 py-1 text-[11px] font-extrabold text-white hover:bg-teal-800"
                    >
                      {copiedScriptId === `sel-${item.id}` ? "Copiada ✓" : "Copiar frase"}
                    </button>
                  </div>
                )}

                <p className="text-[10px] text-slate-400">
                  Respaldo científico: {item.evidenceRef} · Ref. técnica: {item.triggerGenes.join(", ")}. Nunca suspendas un medicamento recetado sin indicación médica.
                </p>
              </div>
            );
          })()}
        </div>
      </section>

      {/* REDESIGNED & CLARIFIED: "Tu Plan Práctico en 3 Pasos" (replaces confusing "1+1+1") */}
      <section className="rounded-3xl border border-emerald-200 bg-gradient-to-br from-emerald-50/60 via-white to-teal-50/50 p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <h3 className="text-base font-extrabold text-slate-900">
              Tu Plan Práctico en 3 Pasos (para pasar de leer a actuar sin abrumarte)
            </h3>
            <p className="mt-0.5 max-w-2xl text-xs text-slate-600">
              Leer un reporte largo rara vez cambia el día a día. La psicología de la salud demuestra que enfocarse en solo{" "}
              <strong>3 pasos simples</strong> (una precaución inmediata, un hábito unido a una rutina diaria y un control médico agendado) multiplica los resultados reales.
            </p>
          </div>
          {firstCheckup && (
            <button
              type="button"
              onClick={() =>
                downloadIcs(
                  "recordatorio-control-preventivo.ics",
                  buildDiscreetIcsEvent({
                    titleDiscreet: "Control preventivo anual — llevar resumen",
                    description: `Recordatorio privado: consultar en visita médica sobre ${firstCheckup.siguiente_examen.titulo}.`,
                    daysFromNow: 30,
                  }),
                )
              }
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-extrabold text-white shadow-2xs hover:bg-emerald-700"
            >
              <CalendarPlus className="h-3.5 w-3.5" />
              Agendar control en mi calendario
            </button>
          )}
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <div className="rounded-2xl bg-white p-4 ring-1 ring-rose-200 text-xs">
            <span className="inline-block rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-extrabold text-rose-900">
              Paso 1 · Seguridad hoy
            </span>
            <p className="mt-2 leading-relaxed text-slate-800">
              {plainHardStops[0] ||
                "Guarda tu Pasaporte QR o copia tus Antecedentes Genéticos arriba para tenerlos a mano en farmacia y consulta."}
            </p>
          </div>

          <div className="rounded-2xl bg-white p-4 ring-1 ring-emerald-300 text-xs space-y-2">
            <span className="inline-block rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-extrabold text-emerald-900">
              Paso 2 · Un hábito semanal con disparador
            </span>
            <p className="text-[11px] text-slate-600">
              Elige un momento fijo de tu semana y asócialo a una acción concreta:
            </p>
            <select
              value={ifCue}
              onChange={(e) => {
                setIfCue(e.target.value);
                setPlanSaved(false);
              }}
              aria-label="Cuándo lo haré"
              className="w-full rounded-xl border border-emerald-300 bg-emerald-50/40 px-2.5 py-1.5 text-[11px] font-semibold text-slate-800"
            >
              <option value="Cuando vaya a la farmacia o me entreguen una receta nueva">
                Cuando vaya a la farmacia o reciba receta…
              </option>
              <option value="Después de almorzar lunes, miércoles y viernes">
                Después de almorzar lunes, miércoles y viernes…
              </option>
              <option value="En reuniones sociales donde haya bebidas">
                En reuniones sociales donde haya alcohol…
              </option>
              <option value="Cada domingo por la mañana">Cada domingo por la mañana…</option>
            </select>
            <input
              type="text"
              value={thenHabit}
              onChange={(e) => {
                setThenHabit(e.target.value);
                setPlanSaved(false);
              }}
              aria-label="Qué acción concreta haré"
              placeholder={firstHabitSuggestion}
              className="w-full rounded-xl border border-emerald-300 bg-white px-2.5 py-1.5 text-[11px] text-slate-900"
            />
            <button
              type="button"
              onClick={() => setPlanSaved(true)}
              className="w-full rounded-xl bg-emerald-600 py-1.5 text-[11px] font-extrabold text-white hover:bg-emerald-700"
            >
              {planSaved ? "Compromiso guardado en este dispositivo ✓" : "Guardar mi compromiso semanal"}
            </button>
          </div>

          <div className="rounded-2xl bg-white p-4 ring-1 ring-indigo-200 text-xs">
            <span className="inline-block rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-extrabold text-indigo-900">
              Paso 3 · Próximo control médico
            </span>
            <p className="mt-2 leading-relaxed text-slate-800">
              {firstCheckup
                ? `${firstCheckup.siguiente_examen.titulo} (${firstCheckup.siguiente_examen.tat || "coordinar con tu médico"}).`
                : "Mantener controles clínicos básicos por edad (colesterol, presión arterial, Lipoproteína(a) 1 vez en la vida)."}
            </p>
          </div>
        </div>
      </section>

      {/* Transparent Collapsible Drawers (Plain Spanish Labels) */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "vus" ? null : "vus")}
          className="flex items-center justify-between rounded-2xl border border-violet-200 bg-violet-50 px-3.5 py-3 text-left text-xs font-extrabold text-violet-950 hover:bg-violet-100"
        >
          <span className="inline-flex items-center gap-1.5">
            <Clock className="h-4 w-4 text-violet-600" />
            Variantes en pausa ({vusDrawer.total})
          </span>
          {openDrawer === "vus" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "blind" ? null : "blind")}
          className="flex items-center justify-between rounded-2xl border border-amber-300 bg-amber-50 px-3.5 py-3 text-left text-xs font-extrabold text-amber-950 hover:bg-amber-100"
        >
          <span className="inline-flex items-center gap-1.5">
            <EyeOff className="h-4 w-4 text-amber-600" />
            No medido por tu prueba ({blindDrawer.total})
          </span>
          {openDrawer === "blind" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "noise" ? null : "noise")}
          className="flex items-center justify-between rounded-2xl border border-slate-200 bg-slate-100 px-3.5 py-3 text-left text-xs font-extrabold text-slate-800 hover:bg-slate-200"
        >
          <span>Descartado sin evidencia ({noiseDrawer.total})</span>
          {openDrawer === "noise" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "vault" ? null : "vault")}
          className="flex items-center justify-between rounded-2xl border border-slate-300 bg-white px-3.5 py-3 text-left text-xs font-extrabold text-slate-800 hover:bg-slate-50"
        >
          <span className="inline-flex items-center gap-1.5">
            <Lock className="h-4 w-4 text-slate-600" />
            Bóveda protegida ({vaultDrawer.length})
          </span>
          {openDrawer === "vault" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>
      </div>

      {openDrawer === "vus" && (
        <div className="rounded-2xl border border-violet-200 bg-violet-50/60 p-4 text-xs space-y-2.5">
          <p className="font-bold text-violet-950">{vusDrawer.nota}</p>
          {vusDrawer.items.length === 0 ? (
            <p className="text-slate-600">No hay variantes inciertas en esta consulta.</p>
          ) : (
            vusDrawer.items.map((v, i) => (
              <div key={i} className="rounded-xl bg-white p-3 ring-1 ring-violet-200 space-y-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-extrabold text-violet-950">
                    {String(v.nombre_claro || v.marcador)} — En pausa científica
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      downloadIcs(
                        `revision-anual-${String(v.marcador).toLowerCase()}.ics`,
                        buildDiscreetIcsEvent({
                          titleDiscreet: "Revisión genética anual con laboratorio",
                          description: `Consultar en laboratorio si hubo actualización científica sobre la variante en ${String(v.marcador)}.`,
                          daysFromNow: 365,
                        }),
                      )
                    }
                    className="inline-flex items-center gap-1 rounded-lg bg-violet-600 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-violet-700"
                  >
                    <CalendarPlus className="h-3.5 w-3.5" />
                    Recordatorio en 12 meses
                  </button>
                </div>
                <p className="text-slate-700">{String(v.que_no_significa)}</p>
              </div>
            ))
          )}
        </div>
      )}

      {openDrawer === "blind" && (
        <div className="rounded-2xl border border-amber-300 bg-amber-50/60 p-4 text-xs space-y-2">
          <p className="font-bold text-amber-950">{blindDrawer.nota}</p>
          {blindDrawer.items.length === 0 ? (
            <p className="text-slate-600">No se detectaron puntos ciegos críticos en los datos enviados.</p>
          ) : (
            blindDrawer.items.map((b, i) => (
              <div key={i} className="rounded-xl bg-white p-3 ring-1 ring-amber-200">
                <p className="font-extrabold text-slate-900">
                  {String(b.nombre_claro || b.marcador)} ·{" "}
                  <span className="text-amber-800">No equivale a luz verde</span>
                </p>
                <p className="mt-0.5 text-slate-700">{String(b.explicacion)}</p>
                <p className="mt-1 font-semibold text-teal-900">
                  Examen que sí puede evaluarlo: {String(b.examen_que_si_lo_lee)}
                </p>
              </div>
            ))
          )}
        </div>
      )}

      {openDrawer === "noise" && (
        <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-xs space-y-2">
          <p className="font-bold text-slate-900">{noiseDrawer.nota}</p>
          {noiseDrawer.items.length === 0 ? (
            <p className="text-slate-600">Sin marcadores descartados en esta consulta.</p>
          ) : (
            noiseDrawer.items.map((n, i) => (
              <div key={i} className="rounded-xl bg-white p-3 ring-1 ring-slate-200">
                <p className="font-extrabold text-slate-900">
                  {String(n.marcador)} — Descartado (no requiere repetir pruebas)
                </p>
                <p className="mt-0.5 text-slate-700">{String(n.por_que_se_filtro)}</p>
              </div>
            ))
          )}
        </div>
      )}

      {openDrawer === "vault" && (
        <div className="rounded-2xl border border-slate-300 bg-white p-4 text-xs space-y-2">
          <p className="font-bold text-slate-900">
            Bóveda protegida (datos que hoy no cambian tu cuidado diario y solo se abren con un especialista si aparece un tratamiento específico)
          </p>
          {vaultDrawer.length === 0 ? (
            <p className="text-slate-600">No hay hallazgos en bóveda protegida.</p>
          ) : (
            vaultDrawer.map((v, i) => (
              <div key={i} className="rounded-xl bg-slate-50 p-3 ring-1 ring-slate-200">
                <p className="font-extrabold text-slate-900">
                  🔒 {String(v.nombre_claro || v.marcador)} — {String(v.estado)}
                </p>
                <p className="mt-0.5 text-slate-700">{String(v.explicacion)}</p>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
