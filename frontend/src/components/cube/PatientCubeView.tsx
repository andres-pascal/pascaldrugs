"use client";

import { useState } from "react";
import {
  AlertTriangle,
  CalendarPlus,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  EyeOff,
  HeartHandshake,
  Lock,
  Pill,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  buildDiscreetIcsEvent,
  OTC_PHARMACY_GUARDRAILS,
  type CubeSliceResponse,
} from "@/lib/cube";

interface PatientCubeViewProps {
  response: CubeSliceResponse;
  caregiverMode?: boolean;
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

interface PatientCardItem {
  cell_id: string;
  titulo: string;
  nivel_alerta: string;
  epistemic_state: string;
  prov_subtype: string;
  credibilidad_tier: number;
  credibilidad_banda: string;
  credibilidad_resumen: string;
  requiere_escudo_antipanico: boolean;
  agencia_primero_eppm: string;
  que_si_significa: string;
  que_no_significa: string;
  relevancia_hoy_vs_futuro: string;
  frecuencia_natural_100?: string | null;
  icon_array_10x10?: PatientIconArray | null;
  siguiente_examen: {
    modalidad: string;
    titulo: string;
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

function downloadIcs(filename: string, content: string) {
  const blob = new Blob([content], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function DualIpdasIconArray({ data }: { data: PatientIconArray }) {
  // Visual 10x10 representation (scaled cleanly even when denominator is 1,000)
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
    <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-3.5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div
          className="grid shrink-0 grid-cols-10 gap-1 rounded-lg bg-white p-2 ring-1 ring-slate-200"
          role="img"
          aria-label={data.caption_plain_es}
        >
          {Array.from({ length: 100 }).map((_, idx) => {
            let color = "bg-slate-200"; // People WITHOUT the event (positive complement)
            if (idx < residualDots) color = "bg-amber-600"; // Residual risk with prevention
            else if (idx < residualDots + preventedDots) color = "bg-emerald-500"; // Prevented (ARR)
            return <span key={idx} className={`h-2.5 w-2.5 rounded-full ${color}`} />;
          })}
        </div>
        <div className="space-y-1.5 text-xs text-slate-700">
          <p className="font-semibold text-slate-900">{data.caption_plain_es}</p>
          {data.uncertainty_ci_90_pct && data.uncertainty_ci_90_pct.length === 2 && (
            <p className="text-[11px] text-slate-600">
              Banda honesta de incertidumbre (90 %): entre{" "}
              <strong>{data.uncertainty_ci_90_pct[0]} %</strong> y{" "}
              <strong>{data.uncertainty_ci_90_pct[1]} %</strong>.
            </p>
          )}
          <div className="flex flex-wrap gap-3 pt-1 text-[11px] font-medium">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
              NO presentan evento ({data.people_without_event_current}/{data.total_people})
            </span>
            <span className="inline-flex items-center gap-1.5 text-emerald-800">
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
              Evitables con prevención ({data.prevented_in_denominator}/{data.total_people})
            </span>
            <span className="inline-flex items-center gap-1.5 text-amber-900">
              <span className="h-2.5 w-2.5 rounded-full bg-amber-600" />
              Riesgo residual ({data.risk_dots_with_active_prevention}/{data.total_people})
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function PatientCubeView({ response, caregiverMode = false }: PatientCubeViewProps) {
  const [calmMode, setCalmMode] = useState(true);
  const [unlockedShields, setUnlockedShields] = useState<Record<string, boolean>>({});
  const [openDrawer, setOpenDrawer] = useState<"blind" | "noise" | "vus" | "vault" | null>(null);
  const [selectedOtcId, setSelectedOtcId] = useState<string>("nsaids_otc");
  const [ifCue, setIfCue] = useState("Al llegar a la farmacia o recibir una receta");
  const [thenHabit, setThenHabit] = useState("reviso mi Pasaporte QR antes de comprar o iniciar un fármaco");
  const [planSaved, setPlanSaved] = useState(false);

  const view = response.rendered_view as Record<string, unknown>;
  const cards = (view.tarjetas_accionables as PatientCardItem[] | undefined) || [];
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

  const presentGenes = new Set(response.cells.map((c) => c.gene_or_domain.toUpperCase()));
  const visibleCards = calmMode ? cards.slice(0, 4) : cards;
  const activeOtc = OTC_PHARMACY_GUARDRAILS.find((o) => o.id === selectedOtcId) || OTC_PHARMACY_GUARDRAILS[0];
  const otcMatchesProfile = activeOtc.triggerGenes.some((g) => presentGenes.has(g));

  const firstHabitSuggestion =
    cards.flatMap((c) => c.acciones_dia_a_dia.habitos_concretos)[0] ||
    "Caminar a paso rápido >=150 min/sem + 2 sesiones de fuerza";
  const firstCheckup = cards.find((c) => c.siguiente_examen.modalidad !== "none");

  return (
    <div className="space-y-5">
      {/* Top Calm Mode & Headline Strip */}
      <div className="rounded-2xl border border-teal-200/80 bg-gradient-to-br from-teal-50/90 to-white p-4 shadow-2xs sm:p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-teal-100/90 px-2.5 py-0.5 text-[11px] font-bold text-teal-900">
              {caregiverMode ? (
                <>
                  <HeartHandshake className="h-3.5 w-3.5" /> Lente Cuidador/a
                </>
              ) : (
                <>
                  <ShieldCheck className="h-3.5 w-3.5" /> Lente Paciente (IPDAS · Anti-Nocebo)
                </>
              )}
            </div>
            <h2 className="text-lg font-extrabold tracking-tight text-slate-900">
              {String(view.titular_principal || "Tu resumen claro y accionable")}
            </h2>
          </div>

          <button
            type="button"
            onClick={() => setCalmMode((prev) => !prev)}
            aria-pressed={calmMode}
            className={`inline-flex shrink-0 items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
              calmMode
                ? "border-teal-700 bg-teal-800 text-white"
                : "border-slate-300 bg-white text-slate-800 hover:bg-slate-50"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            {calmMode ? "Modo Calma: Activo (Solo lo esencial)" : "Modo Calma: Desactivado (Ver todo)"}
          </button>
        </div>

        {/* Active STAT Alerts Banner */}
        {response.active_hard_stops.length > 0 && (
          <div className="mt-4 rounded-xl border border-rose-300 bg-rose-50 p-3.5 text-sm text-rose-950">
            <div className="flex items-center gap-2 font-extrabold text-rose-900">
              <ShieldAlert className="h-4 w-4 shrink-0" />
              Atención prioritaria hoy (comentar con tu médico antes de iniciar o cambiar)
            </div>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs font-medium">
              {response.active_hard_stops.map((hs, i) => (
                <li key={i}>{hs}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Orthogonal Biochemical Overrides */}
        {response.orthogonal_overrides.length > 0 && (
          <div className="mt-3 rounded-xl border border-indigo-200 bg-indigo-50/80 p-3 text-xs text-indigo-950">
            <p className="font-bold text-indigo-900">Nota de exámenes clínicos directos (sin ADN extra):</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4">
              {response.orthogonal_overrides.map((ov, i) => (
                <li key={i}>{ov}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Caregiver Checklist */}
        {caregiverMode && caregiverChecklist.length > 0 && (
          <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50/80 p-3 text-xs text-amber-950">
            <p className="font-bold">Lista rápida para el cuidador/a:</p>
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

      {/* Actionable Cards (Max 4 in Calm Mode) */}
      <div className="space-y-4">
        {visibleCards.map((card) => {
          const isShieldLocked = card.requiere_escudo_antipanico && !unlockedShields[card.cell_id];

          if (isShieldLocked) {
            return (
              <div
                key={card.cell_id}
                className="rounded-2xl border-2 border-amber-300 bg-amber-50/90 p-5 shadow-2xs"
              >
                <div className="flex items-start gap-3">
                  <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-amber-700" />
                  <div className="space-y-2">
                    <span className="inline-block rounded-full bg-amber-200/80 px-2.5 py-0.5 text-[11px] font-extrabold text-amber-950">
                      Escudo Anti-Pánico Bayesiano · Respira primero
                    </span>
                    <h3 className="text-base font-extrabold text-slate-900">
                      Alerta rara en chip comercial ({card.titulo}): 84–96 % de probabilidad de ser un error técnico del chip
                    </h3>
                    <p className="text-sm text-slate-800">
                      En estudios clínicos (<em>Weedon BMJ 2021</em>; <em>Tandy-Connor 2018</em>), la gran mayoría de las alertas raras en microarrays comerciales resultan ser <strong>falsos positivos</strong>. Esto <strong>NO</strong> es un diagnóstico ni justifica decisiones irreversibles hasta confirmarlo en un laboratorio clínico acreditado (CLIA).
                    </p>
                    <p className="rounded-lg bg-white/90 p-2.5 text-xs font-semibold text-slate-800 ring-1 ring-amber-200">
                      Paso exacto sugerido para el lunes: <strong>{card.siguiente_examen.titulo}</strong> ({card.siguiente_examen.costo_orientativo || ""} · {card.siguiente_examen.tat || ""}).
                    </p>
                    <button
                      type="button"
                      onClick={() =>
                        setUnlockedShields((prev) => ({ ...prev, [card.cell_id]: true }))
                      }
                      className="inline-flex items-center gap-1.5 rounded-xl bg-amber-800 px-3.5 py-2 text-xs font-bold text-white transition hover:bg-amber-900"
                    >
                      Entiendo que NO es un diagnóstico — ver detalle y orden confirmatoria
                    </button>
                  </div>
                </div>
              </div>
            );
          }

          return (
            <article
              key={card.cell_id}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5"
            >
              {/* Agency-First EPPM Header */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-base font-extrabold text-slate-900">{card.titulo}</span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                      card.credibilidad_tier === 1
                        ? "bg-emerald-100 text-emerald-900"
                        : card.credibilidad_tier === 2
                          ? "bg-sky-100 text-sky-900"
                          : card.credibilidad_tier === 4
                            ? "bg-amber-100 text-amber-950"
                            : "bg-slate-100 text-slate-800"
                    }`}
                  >
                    {card.credibilidad_banda || `Tier ${card.credibilidad_tier} · ${card.credibilidad_resumen}`}
                  </span>
                </div>
                <span className="text-xs font-semibold text-teal-800">
                  {card.agencia_primero_eppm}
                </span>
              </div>

              {/* Dual Column: What YES / What NO */}
              <div className="mt-3.5 grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl bg-teal-50/70 p-3.5 ring-1 ring-teal-200/70">
                  <p className="text-xs font-extrabold uppercase tracking-wide text-teal-900">
                    Qué SÍ significa hoy
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-slate-800">
                    {card.que_si_significa}
                  </p>
                  <p className="mt-2 text-xs font-semibold text-teal-900">
                    Horizonte: {card.relevancia_hoy_vs_futuro}
                  </p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3.5 ring-1 ring-slate-200">
                  <p className="text-xs font-extrabold uppercase tracking-wide text-slate-700">
                    Qué NO significa (Anti-fatalismo / Anti-falsa tranquilidad)
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-slate-700">
                    {card.que_no_significa}
                  </p>
                </div>
              </div>

              {/* IPDAS 2021 Dual Icon Array */}
              {card.icon_array_10x10 && (
                <div className="mt-3.5">
                  <DualIpdasIconArray data={card.icon_array_10x10} />
                </div>
              )}

              {/* Next Exact Exam + What NOT to Order */}
              {card.siguiente_examen.modalidad !== "none" && (
                <div className="mt-3.5 rounded-xl border border-amber-200 bg-amber-50/60 p-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-extrabold text-amber-950">
                      Siguiente paso exacto: {card.siguiente_examen.titulo}
                    </p>
                    <button
                      type="button"
                      onClick={() =>
                        downloadIcs(
                          `control-preventivo-${card.titulo.toLowerCase()}.ics`,
                          buildDiscreetIcsEvent({
                            titleDiscreet: "Control preventivo de salud — llevar resumen",
                            description: `Consultar en visita médica sobre: ${card.siguiente_examen.titulo}. (Recordatorio privado 0% PHI)`,
                            daysFromNow: card.siguiente_examen.urgencia === "STAT_24_72H" ? 2 : 14,
                          }),
                        )
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-amber-900 ring-1 ring-amber-300 hover:bg-amber-100"
                    >
                      <CalendarPlus className="h-3.5 w-3.5" />
                      Recordatorio .ics discreto
                    </button>
                  </div>
                  <p className="mt-1 text-slate-700">{card.siguiente_examen.por_que}</p>
                  {card.siguiente_examen.que_no_pedir.length > 0 && (
                    <p className="mt-1.5 font-semibold text-rose-900">
                      Qué NO pedir: {card.siguiente_examen.que_no_pedir[0]}
                    </p>
                  )}
                </div>
              )}

              {/* Quantified Daily Modifiable Habits */}
              <div className="mt-3.5 rounded-xl border border-emerald-200/80 bg-emerald-50/50 p-3.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-extrabold text-emerald-950">
                    Acciones cotidianas modificables basadas en evidencia
                  </p>
                  {card.acciones_dia_a_dia.nnt_texto && (
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-900">
                      {card.acciones_dia_a_dia.nnt_texto}
                    </span>
                  )}
                </div>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-800">
                  {card.acciones_dia_a_dia.habitos_concretos.slice(0, calmMode ? 3 : 6).map((h, i) => (
                    <li key={i}>{h}</li>
                  ))}
                </ul>
                <p className="mt-2 border-t border-emerald-200/70 pt-2 text-[11px] font-semibold text-emerald-950">
                  Regla de no sustitución: {card.acciones_dia_a_dia.regla_no_sustitucion}
                </p>
                {card.acciones_dia_a_dia.senales_alarma_urgencias.length > 0 && (
                  <p className="mt-1.5 text-[11px] font-semibold text-rose-800">
                    Señales de alarma (consultar de inmediato):{" "}
                    {card.acciones_dia_a_dia.senales_alarma_urgencias.join(" · ")}
                  </p>
                )}
              </div>
            </article>
          );
        })}

        {calmMode && cards.length > 4 && (
          <button
            type="button"
            onClick={() => setCalmMode(false)}
            className="w-full rounded-xl border border-slate-200 bg-white py-2.5 text-xs font-bold text-teal-800 hover:bg-teal-50"
          >
            Ver las {cards.length - 4} tarjetas adicionales (desactivar Modo Calma)
          </button>
        )}
      </div>

      {/* Pattern 1: Pharmacy / OTC Counter Quick Interceptor ("Pregunta antes de tomar") */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5">
        <div className="flex items-center gap-2">
          <Pill className="h-5 w-5 text-teal-700" />
          <div>
            <h3 className="text-sm font-extrabold text-slate-900">
              Pregunta antes de comprar o tomar (Mostrador de Farmacia / OTC)
            </h3>
            <p className="text-xs text-slate-600">
              Verificación en 10 segundos antes de analgésicos, antigripales, suplementos o gotas.
            </p>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {OTC_PHARMACY_GUARDRAILS.map((item) => {
            const hit = item.triggerGenes.some((g) => presentGenes.has(g));
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setSelectedOtcId(item.id)}
                className={`rounded-xl border px-2.5 py-1.5 text-xs font-bold transition ${
                  selectedOtcId === item.id
                    ? "border-teal-700 bg-teal-800 text-white"
                    : hit
                      ? "border-rose-300 bg-rose-50 text-rose-900 hover:bg-rose-100"
                      : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                {hit ? "● " : ""}
                {item.categoryLabel}
              </button>
            );
          })}
        </div>

        <div
          className={`mt-3 rounded-xl border p-3.5 text-xs ${
            otcMatchesProfile
              ? "border-rose-300 bg-rose-50/80 text-rose-950"
              : "border-slate-200 bg-slate-50 text-slate-800"
          }`}
        >
          <p className="font-extrabold">
            {otcMatchesProfile
              ? `ALERTA ACTIVA EN TU PERFIL (${activeOtc.triggerGenes.filter((g) => presentGenes.has(g)).join(", ")}): `
              : "Guía preventiva general: "}
            {activeOtc.headline}
          </p>
          <p className="mt-1 text-slate-700">
            <strong>Ejemplos:</strong> {activeOtc.examples}
          </p>
          <p className="mt-1 font-semibold text-teal-900">
            Alternativa más segura para preguntar en farmacia: {activeOtc.saferAlternative}
          </p>
          <p className="mt-1.5 text-[11px] text-slate-500">
            Fuente: {activeOtc.evidenceRef}. Nunca suspendas un medicamento crónico recetado sin tu médico.
          </p>
        </div>
      </section>

      {/* Pattern 2: "Mi Plan 1+1+1" with If-Then Implementation Intention Builder */}
      <section className="rounded-2xl border border-teal-200 bg-white p-4 shadow-2xs sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-extrabold text-slate-900">
              Mi Plan 1 + 1 + 1 (Regla «Si-Entonces» — sin sobrecarga)
            </h3>
            <p className="text-xs text-slate-600">
              Convertir un objetivo en un gatillo concreto («Si ocurre X → haré Y») duplica la constancia real (Gollwitzer, d=0,65).
            </p>
          </div>
          {firstCheckup && (
            <button
              type="button"
              onClick={() =>
                downloadIcs(
                  "calendario-chequeo-ortogonal.ics",
                  buildDiscreetIcsEvent({
                    titleDiscreet: "Control preventivo anual — llevar resumen",
                    description: `Recordatorio privado (0% PHI): consultar ${firstCheckup.siguiente_examen.titulo}.`,
                    daysFromNow: 30,
                  }),
                )
              }
              className="inline-flex items-center gap-1 rounded-xl border border-teal-300 bg-teal-50 px-3 py-1.5 text-xs font-bold text-teal-900 hover:bg-teal-100"
            >
              <CalendarPlus className="h-3.5 w-3.5" />
              Agendar chequeo (.ics privado)
            </button>
          )}
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-slate-50 p-3 ring-1 ring-slate-200 text-xs">
            <span className="font-extrabold text-teal-900">1 · Seguridad HOY</span>
            <p className="mt-1 text-slate-700">
              {response.active_hard_stops[0] ||
                "Guardar el QR de tu Pasaporte Genómico para mostrarlo en farmacia o urgencias."}
            </p>
          </div>
          <div className="rounded-xl bg-emerald-50/70 p-3 ring-1 ring-emerald-200 text-xs space-y-2">
            <span className="font-extrabold text-emerald-950">2 · Mi Hábito «Si-Entonces»</span>
            <select
              value={ifCue}
              onChange={(e) => {
                setIfCue(e.target.value);
                setPlanSaved(false);
              }}
              aria-label="Situación disparadora SI"
              className="w-full rounded-lg border border-emerald-300 bg-white px-2 py-1 text-[11px] font-medium text-slate-800"
            >
              <option value="Al llegar a la farmacia o recibir una receta">SI llego a la farmacia o recibo receta…</option>
              <option value="Al terminar de almorzar lunes, miércoles y viernes">SI termino de almorzar L/M/V…</option>
              <option value="Al sentarme en una reunión social">SI estoy en una reunión social…</option>
              <option value="Los domingos al medirme la presión">SI me mido la presión el domingo…</option>
            </select>
            <input
              type="text"
              value={thenHabit}
              onChange={(e) => {
                setThenHabit(e.target.value);
                setPlanSaved(false);
              }}
              aria-label="Acción concreta ENTONCES"
              placeholder={firstHabitSuggestion}
              className="w-full rounded-lg border border-emerald-300 bg-white px-2 py-1 text-[11px] text-slate-800"
            />
            <button
              type="button"
              onClick={() => setPlanSaved(true)}
              className="rounded-lg bg-emerald-700 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-emerald-800"
            >
              {planSaved ? "Compromiso guardado localmente ✓" : "Fijar mi regla Si-Entonces"}
            </button>
          </div>
          <div className="rounded-xl bg-indigo-50/70 p-3 ring-1 ring-indigo-200 text-xs">
            <span className="font-extrabold text-indigo-950">3 · Chequeo Ortogonal</span>
            <p className="mt-1 text-slate-700">
              {firstCheckup
                ? `${firstCheckup.siguiente_examen.titulo} (${firstCheckup.siguiente_examen.tat || "coordinar en consulta"}).`
                : "Mantener controles clínicos por edad (LDL/ApoB, Lp(a) 1 vez en la vida, PA <120/80)."}
            </p>
          </div>
        </div>
      </section>

      {/* Transparent Drawers: VUS Lane, Blind Spots, Filtered Noise, Vault */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "vus" ? null : "vus")}
          className="flex items-center justify-between rounded-xl border border-violet-200 bg-violet-50/70 px-3.5 py-2.5 text-left text-xs font-bold text-violet-950 hover:bg-violet-100"
        >
          <span className="inline-flex items-center gap-1.5">
            <Clock className="h-4 w-4 text-violet-700" />
            VUS en Pausa ({vusDrawer.total})
          </span>
          {openDrawer === "vus" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "blind" ? null : "blind")}
          className="flex items-center justify-between rounded-xl border border-amber-200 bg-amber-50/70 px-3.5 py-2.5 text-left text-xs font-bold text-amber-950 hover:bg-amber-100"
        >
          <span className="inline-flex items-center gap-1.5">
            <EyeOff className="h-4 w-4 text-amber-700" />
            Puntos Ciegos ({blindDrawer.total})
          </span>
          {openDrawer === "blind" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "noise" ? null : "noise")}
          className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-100/80 px-3.5 py-2.5 text-left text-xs font-bold text-slate-800 hover:bg-slate-200/70"
        >
          <span>Ruido Descartado ({noiseDrawer.total})</span>
          {openDrawer === "noise" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={() => setOpenDrawer(openDrawer === "vault" ? null : "vault")}
          className="flex items-center justify-between rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-left text-xs font-bold text-slate-800 hover:bg-slate-50"
        >
          <span className="inline-flex items-center gap-1.5">
            <Lock className="h-4 w-4 text-slate-600" />
            Bóveda PIN ({vaultDrawer.length})
          </span>
          {openDrawer === "vault" ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>
      </div>

      {openDrawer === "vus" && (
        <div className="rounded-2xl border border-violet-200 bg-violet-50/50 p-4 text-xs space-y-2.5">
          <p className="font-bold text-violet-950">{vusDrawer.nota}</p>
          {vusDrawer.items.length === 0 ? (
            <p className="text-slate-600">No hay Variantes de Significado Incierto (VUS) en esta consulta.</p>
          ) : (
            vusDrawer.items.map((v, i) => (
              <div key={i} className="rounded-xl bg-white p-3 ring-1 ring-violet-200 space-y-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-extrabold text-violet-950">
                    {String(v.marcador)} {v.hgvs ? `(${String(v.hgvs)})` : ""} — En Pausa Científica
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      downloadIcs(
                        `reclasificacion-vus-${String(v.marcador).toLowerCase()}.ics`,
                        buildDiscreetIcsEvent({
                          titleDiscreet: "Revisión genética anual (reclasificación de laboratorio)",
                          description: `Consultar en laboratorio clínico / ClinVar si hubo reclasificación de la variante en ${String(v.marcador)} (0% PHI).`,
                          daysFromNow: 365,
                        }),
                      )
                    }
                    className="inline-flex items-center gap-1 rounded-lg bg-violet-700 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-violet-800"
                  >
                    <CalendarPlus className="h-3.5 w-3.5" />
                    Recordatorio .ics (12 meses)
                  </button>
                </div>
                <p className="text-slate-700">{String(v.que_no_significa)}</p>
              </div>
            ))
          )}
        </div>
      )}

      {openDrawer === "blind" && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50/50 p-4 text-xs space-y-2">
          <p className="font-bold text-amber-950">{blindDrawer.nota}</p>
          {blindDrawer.items.length === 0 ? (
            <p className="text-slate-600">No se detectaron puntos ciegos críticos en los loci enviados.</p>
          ) : (
            blindDrawer.items.map((b, i) => (
              <div key={i} className="rounded-xl bg-white p-3 ring-1 ring-amber-200">
                <p className="font-extrabold text-slate-900">
                  {String(b.marcador)} · <span className="text-amber-800">No es luz verde</span>
                </p>
                <p className="mt-0.5 text-slate-700">{String(b.explicacion)}</p>
                <p className="mt-1 font-semibold text-teal-900">
                  Examen que sí lo evalúa: {String(b.examen_que_si_lo_lee)}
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
            <p className="text-slate-600">Sin marcadores de ruido descartados en esta consulta.</p>
          ) : (
            noiseDrawer.items.map((n, i) => (
              <div key={i} className="rounded-xl bg-white p-3 ring-1 ring-slate-200">
                <p className="font-extrabold text-slate-900">
                  {String(n.marcador)} — Descartado (0 repeticiones de ADN)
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
            Bóveda Condicional (hallazgos protegidos que solo se desbloquean con médico en un contexto terapéutico específico)
          </p>
          {vaultDrawer.length === 0 ? (
            <p className="text-slate-600">No hay hallazgos en bóveda condicional.</p>
          ) : (
            vaultDrawer.map((v, i) => (
              <div key={i} className="rounded-xl bg-slate-50 p-3 ring-1 ring-slate-200">
                <p className="font-extrabold text-slate-900">
                  🔒 {String(v.marcador)} — {String(v.estado)}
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
