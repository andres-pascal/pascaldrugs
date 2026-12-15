"use client";

import { useEffect, useState } from "react";
import { CATALOG_METRICS } from "@/lib/brand";
import { PascalCompanion, PascalLevelsGuide } from "./PascalCompanion";
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  CalendarRange,
  CheckCircle2,
  Compass,
  FlaskConical,
  GitCompareArrows,
  Globe,
  Layers,
  Lock,
  Pill,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  X,
} from "lucide-react";

const TOUR_STORAGE_KEY = "pascal_tour_seen_v1";

export function hasSeenOnboardingTour(): boolean {
  if (typeof window === "undefined") return true;
  try {
    return window.localStorage.getItem(TOUR_STORAGE_KEY) === "done";
  } catch {
    return true;
  }
}

export function markOnboardingTourSeen(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(TOUR_STORAGE_KEY, "done");
  } catch {
    // Ignore restricted localStorage environments
  }
}

interface TourStep {
  id: string;
  badge: string;
  title: string;
  subtitle: string;
  accentBg: string;
  accentText: string;
  accentBorder: string;
  highlights: string[];
  proTip: string;
  Icon: typeof Globe;
}

const TOUR_STEPS: TourStep[] = [
  {
    id: "lenses_country",
    badge: "Inicio rápido",
    title: "Elige tu país y la lente adecuada",
    subtitle:
      "Un mismo esquema de medicamentos se adapta automáticamente a quien lo consulta y al país donde vive.",
    accentBg: "bg-teal-50",
    accentText: "text-teal-900",
    accentBorder: "border-teal-200",
    Icon: Globe,
    highlights: [
      "País de referencia (arriba a la izquierda): ajusta marcas comerciales locales, horarios de comidas (LATAM vs España), números de urgencia y portal sanitario.",
      "Para mí: explica con lenguaje cotidiano, tranquilo y sin tecnicismos qué revisar primero.",
      "Cuidador/a: organiza el cuidado en casa, alertas de caídas/sedación y hoja impresa con registro de horas.",
      "Profesional: desbloquea fenoconversión CYP/PGx, sugerencias clínicas de toma, editor de pautas y correo a cuidadores (previa ratificación de profesional habilitado).",
    ],
    proTip: "Puedes cambiar de lente en cualquier momento sin volver a ingresar los medicamentos.",
  },
  {
    id: "intake_search",
    badge: "Ingreso de medicamentos",
    title: "Buscador inteligente por genérico, marca o combinación",
    subtitle:
      "Escribe principios activos o nombres comerciales de España y LATAM (p. ej. Rexulti, Fexuclue, Eutirox, Trinomia o Vimovo).",
    accentBg: "bg-sky-50",
    accentText: "text-sky-900",
    accentBorder: "border-sky-200",
    Icon: Pill,
    highlights: [
      "Expande combinaciones fijas (como Trinomia, Vimovo, Biktarvy o Sinalgen) para detectar duplicidades ocultas.",
      "Marca con íconos la Etapa (por empezar, crónico, puntual) y Quién lo indicó (receta médica, farmacia o cuenta propia).",
      "¿Notaste algún síntoma nuevo? Escribe libremente con autocompletado no-nocebo (+55 molestias cotidianas) para cruzarlo con tu tratamiento.",
    ],
    proTip: "Si prefieres probar con un ejemplo real antes de escribir los tuyos, despliega «Esquemas frecuentes para probar en 1 clic».",
  },
  {
    id: "summary_by_drug",
    badge: "Niveles de Pascal y Resumen",
    title: "Niveles de Pascal, Resumen y vista Por medicamento",
    subtitle:
      "Pascal te indica con su postura y color si todo es esperado, si conviene preguntar detalles o si hay que confirmar hoy.",
    accentBg: "bg-emerald-50",
    accentText: "text-emerald-900",
    accentBorder: "border-emerald-200",
    Icon: Layers,
    highlights: [
      "Resumen: prioriza lo más importante primero (qué confirmar antes de la primera dosis, duplicidades, alergias o resumen clínico de 30 s).",
      "Por medicamento: selecciona un solo fármaco a la vez y revisa su horario, sus cruces propios, su perfil farmacogenómico (CPIC/FDA) y consejos prácticos.",
    ],
    proTip: "También puedes pulsar «¿Qué significa?» junto a Pascal en cualquier resultado para ver sus 3 niveles en detalle.",
  },
  {
    id: "pillbox_mobile",
    badge: "Módulo Pastillero y horario",
    title: "Pastillero visual, PDF, alarmas al celular, QR, WhatsApp y correo",
    subtitle:
      "Convierte el esquema en un plan práctico para la nevera, el celular del paciente o el equipo de cuidado familiar.",
    accentBg: "bg-amber-50",
    accentText: "text-amber-950",
    accentBorder: "border-amber-200",
    Icon: CalendarRange,
    highlights: [
      "Pastillero visual en 5 franjas (Ayunas → Noche) y Calendario semanal (L–D) con separaciones seguras (ej. calcio/hierro vs levotiroxina).",
      "Hoja imprimible PDF para Cuidador/a: desglosa fármacos de 2 o más tomas diarias con espacio en blanco («Hora dada: ____ : ____» y «☐ __:__») para anotar la hora real.",
      "Llevar al celular (Gratis · 0 % PHI): descarga alarmas recurrentes al calendario (.ics o Google Calendar), tarjeta PNG, WhatsApp o QR en consulta.",
    ],
    proTip: "En modo Profesional incluye «Sugerencia clínica de toma», editor de horarios/comidas y redactor de correo para familiares/cuidadores.",
  },
  {
    id: "interactions_alternatives",
    badge: "Módulo Cruces y mapa",
    title: "Interacciones con alternativas terapéuticas validadas",
    subtitle:
      "No solo detecta riesgos entre medicamentos: propone opciones con menor riesgo de cruce a valorar con el prescriptor.",
    accentBg: "bg-rose-50",
    accentText: "text-rose-950",
    accentBorder: "border-rose-200",
    Icon: GitCompareArrows,
    highlights: [
      `Cruza ${CATALOG_METRICS.inns} principios activos (${CATALOG_METRICS.medications} medicamentos + ${CATALOG_METRICS.supplements} suplementos diferenciados), ${CATALOG_METRICS.combos} combinaciones en 1 pastilla, ${CATALOG_METRICS.ddis} reglas curadas FDA/AEMPS/EMA/CPIC, fenoconversión CYP450 y carga sedante (ACB).`,
      "Cada interacción relevante incluye «Opciones con menor riesgo de cruce» filtradas frente al resto de tu esquema (p. ej. evita sugerir un fármaco QT si ya tomas amiodarona).",
      "Tablas comparativas de la misma familia (protectores gástricos/P-CAB, estatinas, antidepresivos, antibióticos, antihistamínicos, antiepilépticos y más).",
    ],
    proTip: "Pascal informa para decidir mejor junto a tu médico o farmacéutico; nunca suspendas tratamientos crónicos por tu cuenta.",
  },
  {
    id: "guidelines_lines",
    badge: "Módulo Guías y líneas",
    title: "Guías Clínicas, Match por Medicamento y Líneas de Tratamiento",
    subtitle:
      "Identifica al instante en qué enfermedad, línea de tratamiento (1.ª/2.ª/3.ª) y grado de recomendación encaja cada medicamento consultado.",
    accentBg: "bg-indigo-50",
    accentText: "text-indigo-950",
    accentBorder: "border-indigo-200",
    Icon: Layers,
    highlights: [
      "Mapa Fármaco → Guía: para cada medicamento muestra enfermedad de referencia, línea terapéutica (1.ª, 2.ª o 3.ª línea), guía internacional (ESC, ADA, KDIGO, GINA, GOLD, ARIA/EAACI, Maastricht VI, OMS, CPIC) y grado de recomendación oficial (Clase I·A, Grado A, GRADE Fuerte).",
      "Adaptación local activa por país (MINSAL/GES, GuíaSalud/SNS, CENETEC, MinSalud/PBS, CONITEC/SUS, NICE, FDA) y vista en español llano con 3 preguntas listas para consulta.",
      "También disponible sin cargar medicamentos desde el botón «Guías» en la cabecera (/guias).",
    ],
    proTip: "100 % bibliográfico (No-SaMD): orienta la conversación clínica y siempre se individualiza con el médico tratante.",
  },
  {
    id: "exams_guidelines",
    badge: "Módulo Exámenes",
    title: "Exámenes («Día de Examen») sin ingresar cifras personales",
    subtitle:
      "Comprende para qué sirve cada examen de laboratorio y qué trampas evitar la mañana de la extracción.",
    accentBg: "bg-emerald-50",
    accentText: "text-emerald-950",
    accentBorder: "border-emerald-200",
    Icon: FlaskConical,
    highlights: [
      "Pacientes y cuidadores: explica en 1 frase para qué se pide cada examen, «Qué SÍ es y Qué NO es», protocolo Día de Examen (p. ej. Levotiroxina/Tacrolimus/Litio después del pinchazo, biotina o pausa de IBP en H. pylori) y 3 preguntas listas para el médico.",
      "Profesionales: matriz No-SaMD de 17 biomarcadores y umbrales publicados (TFGe, K+, INR, QTc, Ley de Hy, CPK, RAN).",
    ],
    proTip: "Sin registro ni datos personales: nunca te pediremos subir informes ni teclear tus valores de laboratorio.",
  },
  {
    id: "symptoms_privacy",
    badge: "Módulo Síntomas y privacidad",
    title: "Consulta de molestias sin alarmismo y privacidad 0 % PHI",
    subtitle:
      "Revisa cualquier molestia nueva de forma pasiva y segura, sin crear cuentas ni dejar huella en servidores.",
    accentBg: "bg-indigo-50",
    accentText: "text-indigo-950",
    accentBorder: "border-indigo-200",
    Icon: Activity,
    highlights: [
      "Evaluador pasivo de molestias: distingue efectos esperables y leves de señales de alarma que requieren evaluación hoy, usando el teléfono de urgencias de tu país.",
      "Sin registro ni datos personales: tus medicamentos, síntomas, alarmas .ics y correos se procesan solo en tu navegador y nunca se almacenan en base de datos.",
      "Puedes volver a abrir este recorrido cuando quieras desde el botón «Guía rápida» en la barra superior.",
    ],
    proTip: "¡Listo! Ya conoces todos los módulos de Pascal y puedes empezar de inmediato.",
  },
];

interface PascalOnboardingTourProps {
  open: boolean;
  initialMode: "welcome" | "tour";
  onClose: () => void;
}

export function PascalOnboardingTour({
  open,
  initialMode,
  onClose,
}: PascalOnboardingTourProps) {
  const [stage, setStage] = useState<"welcome" | "tour">(initialMode);
  const [stepIdx, setStepIdx] = useState(0);

  useEffect(() => {
    if (open) {
      setStage(initialMode);
      setStepIdx(0);
    }
  }, [open, initialMode]);

  useEffect(() => {
    if (!open) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        markOnboardingTourSeen();
        onClose();
      } else if (stage === "tour" && e.key === "ArrowRight") {
        setStepIdx((prev) => Math.min(TOUR_STEPS.length - 1, prev + 1));
      } else if (stage === "tour" && e.key === "ArrowLeft") {
        setStepIdx((prev) => Math.max(0, prev - 1));
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, stage, onClose]);

  if (!open) return null;

  const finishAndClose = () => {
    markOnboardingTourSeen();
    onClose();
  };

  if (stage === "welcome") {
    return (
      <div
        className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-4"
        role="dialog"
        aria-modal="true"
        aria-labelledby="pascal-welcome-title"
      >
        <div className="flex max-h-[90dvh] w-full max-w-xl flex-col overflow-hidden rounded-3xl border border-teal-200 bg-white shadow-2xl">
          <div className="shrink-0 bg-gradient-to-r from-teal-900 via-teal-800 to-slate-900 px-5 py-4 text-white sm:px-6 sm:py-5">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3.5">
                <PascalCompanion
                  mood="calm"
                  size="sm"
                  animated
                  className="ring-white/45"
                />
                <div>
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] font-semibold text-teal-100">
                    <Sparkles className="h-3 w-3" aria-hidden="true" />
                    Guía abierta y gratuita · 0 % PHI
                  </span>
                  <h2 id="pascal-welcome-title" className="mt-1 text-lg font-bold tracking-tight sm:text-xl">
                    ¡Bienvenido/a a Pascal!
                  </h2>
                </div>
              </div>
              <button
                type="button"
                onClick={finishAndClose}
                aria-label="Cerrar bienvenida e ir directo a Pascal"
                className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl text-teal-100 hover:bg-white/10 hover:text-white"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto p-5 sm:p-6">
            <p className="text-sm leading-relaxed text-slate-800">
              ¿Quieres hacer un <strong>recorrido rápido de 1 minuto</strong> por los módulos para
              ver qué hace cada uno, o <strong>ya los conoces</strong> y prefieres pasar directo a
              usarlos?
            </p>

            <div className="grid gap-2 sm:grid-cols-2">
              {[
                { Icon: Globe, label: "País y 3 lentes (Paciente, Cuidador, Profesional)" },
                { Icon: Pill, label: "Buscador marcas/genéricos y síntomas" },
                { Icon: Layers, label: "Resumen y vista Por medicamento" },
                { Icon: CalendarRange, label: "Pastillero, PNG, PDF, alarmas, QR y correo" },
                { Icon: GitCompareArrows, label: "Cruces, vías CYP y alternativas" },
                { Icon: ShieldCheck, label: "Síntomas sin alarmismo y privacidad 0 % PHI" },
              ].map(({ Icon, label }) => (
                <div
                  key={label}
                  className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2 text-xs font-medium text-slate-800"
                >
                  <Icon className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                  <span>{label}</span>
                </div>
              ))}
            </div>

            <p className="flex items-center gap-1.5 text-[11px] text-slate-500">
              <Lock className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
              Solo te lo preguntaremos la primera vez; siempre podrás reabrirlo desde el botón{" "}
              <strong>Tour</strong> arriba.
            </p>
          </div>

          <div className="shrink-0 flex flex-col gap-2 border-t border-slate-100 bg-slate-50/80 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-end sm:px-6">
            <button
              type="button"
              onClick={finishAndClose}
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              <CheckCircle2 className="h-4 w-4 text-slate-600" aria-hidden="true" />
              Ya los conozco, pasar directo a usar Pascal
            </button>
            <button
              type="button"
              onClick={() => {
                setStepIdx(0);
                setStage("tour");
              }}
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-5 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-teal-900"
            >
              <Compass className="h-4 w-4" aria-hidden="true" />
              Sí, hacer el recorrido rápido (6 pasos)
            </button>
          </div>
        </div>
      </div>
    );
  }

  const current = TOUR_STEPS[stepIdx];
  const StepIcon = current.Icon;
  const isFirst = stepIdx === 0;
  const isLast = stepIdx === TOUR_STEPS.length - 1;

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="pascal-tour-step-title"
    >
      <div className="flex max-h-[90dvh] w-full max-w-2xl flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl">
        {/* Progress bar & top strip (pinned) */}
        <div className="shrink-0 border-b border-slate-100 bg-slate-50/90 px-4 py-3 sm:px-6 sm:py-3.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2">
              <span className="inline-flex items-center gap-1 truncate rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-bold text-white">
                <Compass className="h-3 w-3 shrink-0" aria-hidden="true" />
                Paso {stepIdx + 1}/{TOUR_STEPS.length} · {current.badge}
              </span>
              <span className="hidden text-[11px] font-medium text-slate-500 sm:inline">
                Recorrido guiado por los módulos de Pascal
              </span>
            </div>
            <button
              type="button"
              onClick={finishAndClose}
              className="inline-flex min-h-[40px] shrink-0 items-center gap-1 rounded-xl px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200/70 hover:text-slate-900"
            >
              Saltar
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <div className="mt-2.5 flex gap-1.5" aria-label="Progreso del recorrido">
            {TOUR_STEPS.map((st, idx) => (
              <button
                key={st.id}
                type="button"
                onClick={() => setStepIdx(idx)}
                aria-label={`Ir al paso ${idx + 1}: ${st.title}`}
                className={`h-2.5 flex-1 rounded-full transition-all ${
                  idx === stepIdx
                    ? "bg-teal-700"
                    : idx < stepIdx
                      ? "bg-teal-300"
                      : "bg-slate-200 hover:bg-slate-300"
                }`}
              />
            ))}
          </div>
        </div>

        {/* Scrollable Step body — never pushes footer off-screen on 390px phones */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          <div className="flex items-start gap-3">
            <span
              className={`inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border sm:h-11 sm:w-11 ${current.accentBg} ${current.accentBorder} ${current.accentText}`}
            >
              <StepIcon className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <h2
                id="pascal-tour-step-title"
                className="text-base font-bold tracking-tight text-slate-900 sm:text-lg"
              >
                {current.title}
              </h2>
              <p className="mt-0.5 text-xs leading-relaxed text-slate-600 sm:text-sm">
                {current.subtitle}
              </p>
            </div>
          </div>

          <div className={`rounded-2xl border p-3.5 sm:p-4 ${current.accentBg} ${current.accentBorder}`}>
            <ul className="space-y-2 text-xs leading-relaxed text-slate-800 sm:text-[13px]">
              {current.highlights.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <CheckCircle2
                    className={`mt-0.5 h-4 w-4 shrink-0 ${current.accentText}`}
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {current.id === "summary_by_drug" && (
            <div className="space-y-1.5">
              <div className="text-[11px] font-bold tracking-wide text-slate-700 uppercase">
                Los 3 niveles de Pascal:
              </div>
              <PascalLevelsGuide compact />
            </div>
          )}

          <div className="flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-700">
            <Stethoscope className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
            <span>
              <strong>Consejo práctico:</strong> {current.proTip}
            </span>
          </div>
        </div>

        {/* Pinned Footer controls — always reachable on mobile! */}
        <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 bg-slate-50/90 px-4 py-3 sm:px-6 sm:py-3.5">
          <button
            type="button"
            disabled={isFirst}
            onClick={() => setStepIdx((prev) => Math.max(0, prev - 1))}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Anterior
          </button>

          <div className="flex items-center gap-2">
            {!isLast && (
              <button
                type="button"
                onClick={finishAndClose}
                className="hidden min-h-[44px] items-center rounded-xl px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-200/60 hover:text-slate-900 sm:inline-flex"
              >
                Ir directo a usar Pascal
              </button>
            )}
            {isLast ? (
              <button
                type="button"
                onClick={finishAndClose}
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-5 py-2 text-xs font-bold text-white shadow-xs hover:bg-teal-900"
              >
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                ¡Entendido, empezar!
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setStepIdx((prev) => Math.min(TOUR_STEPS.length - 1, prev + 1))}
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-teal-900"
              >
                Siguiente
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
