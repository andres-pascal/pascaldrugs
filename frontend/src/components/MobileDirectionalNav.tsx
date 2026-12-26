"use client";

import { useState } from "react";
import Link from "next/link";
import {
  Activity,
  BookOpenCheck,
  Building2,
  CalendarRange,
  FlaskConical,
  GitCompareArrows,
  MoreHorizontal,
  Pill,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Syringe,
  X,
} from "lucide-react";
import type { ViewMode } from "@/lib/types";

export type ResultModuleId =
  | "summary"
  | "by_drug"
  | "schedule"
  | "interactions"
  | "guidelines"
  | "exams"
  | "symptoms";

interface MobileDirectionalNavProps {
  viewMode: ViewMode;
  isHospitalMode: boolean;
  activeModule: ResultModuleId;
  onSelectModule: (id: ResultModuleId) => void;
  onOpenEmergencyCard?: () => void;
  onToggleLargeText?: () => void;
  largeText?: boolean;
  onOpenOptimizer?: () => void;
  hasOptimizerConflicts?: boolean;
  labels: {
    summary: string;
    meds: string;
    schedule: string;
    interactions: string;
    guidelines: string;
    exams: string;
    symptoms: string;
  };
}

interface NavTabSpec {
  id: ResultModuleId;
  label: string;
  Icon: typeof ShieldCheck;
  badgeDot?: boolean;
}

/**
 * Directional 4-tab mobile thumb-zone navigation (`< sm` only; Desktop `>= sm` unchanged).
 * Replaces cramped 6/7-column icon rows with 4 generous >=54px touch targets tailored to
 * each clinical context (Patient "Hoy", Caregiver "Turnos", Box "Riesgos/Plan", Hospital "Ronda")
 * plus an accessible Bottom-Sheet "Más" containing secondary modules, Senior A+ and SOS card.
 */
export function MobileDirectionalNav({
  viewMode,
  isHospitalMode,
  activeModule,
  onSelectModule,
  onOpenEmergencyCard,
  onToggleLargeText,
  largeText = false,
  onOpenOptimizer,
  hasOptimizerConflicts = false,
  labels,
}: MobileDirectionalNavProps) {
  const [moreOpen, setMoreOpen] = useState(false);

  const primaryTabs: NavTabSpec[] =
    viewMode === "professional"
      ? isHospitalMode
        ? [
            { id: "summary", label: "Ronda 4E", Icon: Building2 },
            { id: "interactions", label: labels.interactions, Icon: GitCompareArrows },
            { id: "by_drug", label: "Kardex", Icon: Pill },
          ]
        : [
            { id: "summary", label: "Riesgos", Icon: ShieldCheck },
            { id: "interactions", label: labels.interactions, Icon: GitCompareArrows },
            { id: "schedule", label: labels.schedule, Icon: CalendarRange },
          ]
      : viewMode === "caregiver"
        ? [
            { id: "schedule", label: "Hoy", Icon: CalendarRange },
            { id: "summary", label: "Alertas", Icon: ShieldCheck },
            { id: "symptoms", label: labels.symptoms, Icon: Activity },
          ]
        : [
            { id: "schedule", label: "Mi Día", Icon: CalendarRange },
            { id: "summary", label: labels.summary, Icon: ShieldCheck },
            { id: "symptoms", label: labels.symptoms, Icon: Activity },
          ];

  const primaryIds = new Set(primaryTabs.map((t) => t.id));
  const secondaryTabs: NavTabSpec[] = (
    [
      { id: "summary" as const, label: labels.summary, Icon: ShieldCheck },
      { id: "by_drug" as const, label: labels.meds, Icon: Pill },
      { id: "schedule" as const, label: labels.schedule, Icon: CalendarRange },
      { id: "interactions" as const, label: labels.interactions, Icon: GitCompareArrows },
      ...(viewMode === "professional"
        ? [{ id: "guidelines" as const, label: labels.guidelines, Icon: BookOpenCheck }]
        : []),
      { id: "exams" as const, label: labels.exams, Icon: FlaskConical },
      { id: "symptoms" as const, label: labels.symptoms, Icon: Activity },
    ] as NavTabSpec[]
  ).filter((t) => !primaryIds.has(t.id));

  const isSecondaryActive = secondaryTabs.some((t) => t.id === activeModule);

  const handleSelect = (id: ResultModuleId) => {
    setMoreOpen(false);
    onSelectModule(id);
  };

  return (
    <>
      {moreOpen && (
        <div
          className="fixed inset-0 z-[60] flex items-end bg-slate-900/50 backdrop-blur-xs sm:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Más herramientas y secciones"
          onClick={() => setMoreOpen(false)}
        >
          <div
            className="w-full rounded-t-2xl border-t border-slate-200 bg-white px-4 pt-3 pb-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 flex items-center justify-between gap-2">
              <span className="text-sm font-extrabold text-slate-900">
                {viewMode === "professional"
                  ? isHospitalMode
                    ? "Más módulos · Hospitalario"
                    : "Más módulos · Box Clínico"
                  : "Más secciones y ayuda"}
              </span>
              <button
                type="button"
                onClick={() => setMoreOpen(false)}
                aria-label="Cerrar menú más"
                className="inline-flex h-9 w-9 items-center justify-center rounded-xl text-slate-600 hover:bg-slate-100"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>

            {viewMode === "professional" && hasOptimizerConflicts && onOpenOptimizer && (
              <button
                type="button"
                onClick={() => {
                  setMoreOpen(false);
                  onOpenOptimizer();
                }}
                className="mb-3 flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-indigo-900 px-3 py-2.5 text-xs font-extrabold text-amber-300 shadow-xs transition hover:bg-indigo-950"
              >
                <Sparkles className="h-4 w-4 shrink-0" aria-hidden="true" />
                Resolver conflictos + Grafo MBE
              </button>
            )}

            <div className="grid grid-cols-2 gap-2">
              {secondaryTabs.map(({ id, label, Icon }) => {
                const active = activeModule === id;
                return (
                  <button
                    key={`more-${id}`}
                    type="button"
                    onClick={() => handleSelect(id)}
                    className={`flex min-h-[50px] items-center gap-2.5 rounded-xl border px-3 py-2 text-left text-xs font-bold transition ${
                      active
                        ? "border-teal-700 bg-teal-800 text-white"
                        : "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100"
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span className="truncate">{label}</span>
                  </button>
                );
              })}
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-100 pt-3">
              {onOpenEmergencyCard && (
                <button
                  type="button"
                  onClick={() => {
                    setMoreOpen(false);
                    onOpenEmergencyCard();
                  }}
                  className="flex min-h-[46px] items-center justify-center gap-1.5 rounded-xl border border-rose-300 bg-rose-50 px-3 py-2 text-xs font-extrabold text-rose-950"
                >
                  <ShieldAlert className="h-4 w-4 text-rose-700" aria-hidden="true" />
                  Tarjeta Urgencias
                </button>
              )}
              {onToggleLargeText && (
                <button
                  type="button"
                  aria-pressed={largeText}
                  onClick={() => {
                    onToggleLargeText();
                    setMoreOpen(false);
                  }}
                  className={`flex min-h-[46px] items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-extrabold ${
                    largeText
                      ? "border-teal-700 bg-teal-800 text-white"
                      : "border-slate-300 bg-white text-slate-800"
                  }`}
                >
                  <span>A+</span>
                  <span>{largeText ? "Letra normal" : "Letra grande"}</span>
                </button>
              )}
              <Link
                href="/vacunas"
                onClick={() => setMoreOpen(false)}
                className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-3 py-2 text-xs font-bold text-teal-950"
              >
                <Syringe className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Vacunas
              </Link>
              {viewMode === "professional" && (
                <Link
                  href="/guias"
                  onClick={() => setMoreOpen(false)}
                  className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-bold text-indigo-950"
                >
                  <BookOpenCheck className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  Biblioteca Guías
                </Link>
              )}
            </div>
          </div>
        </div>
      )}

      <nav
        aria-label="Navegación direccional móvil"
        className="grid grid-cols-4 gap-1.5"
      >
        {primaryTabs.map(({ id, label, Icon }) => {
          const active = activeModule === id;
          return (
            <button
              key={`mob-dir-${id}`}
              type="button"
              aria-current={active ? "page" : undefined}
              onClick={() => handleSelect(id)}
              className={`flex min-h-[54px] flex-col items-center justify-center gap-1 rounded-xl px-1.5 py-1.5 text-[11px] font-extrabold transition-colors duration-75 ${
                active
                  ? viewMode === "professional" && isHospitalMode
                    ? "bg-indigo-800 text-white shadow-xs"
                    : "bg-teal-800 text-white shadow-xs"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{label}</span>
            </button>
          );
        })}

        <button
          type="button"
          aria-expanded={moreOpen}
          onClick={() => setMoreOpen((s) => !s)}
          className={`flex min-h-[54px] flex-col items-center justify-center gap-1 rounded-xl px-1.5 py-1.5 text-[11px] font-extrabold transition-colors duration-75 ${
            moreOpen || isSecondaryActive
              ? "bg-slate-900 text-white shadow-xs"
              : "text-slate-700 hover:bg-slate-100"
          }`}
        >
          <MoreHorizontal className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span className="truncate">Más</span>
        </button>
      </nav>
    </>
  );
}
