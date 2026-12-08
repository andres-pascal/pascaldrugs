"use client";

import Image from "next/image";
import { ArrowRight, CheckCircle2, Eye, ShieldAlert } from "lucide-react";
import type { CompanionMood } from "@/lib/types";

export interface PascalMoodMeta {
  mood: CompanionMood;
  src: string;
  alt: string;
  ringClass: string;
  frameAnimClass: string;
  imgAnimClass: string;
  svgStroke: string;
  radarBorderClass: string;
  badgeText: string;
  shortLabel: string;
  trafficLabel: string;
  badgeClass: string;
  dotClass: string;
  topAccentClass: string;
  activeBorderClass: string;
  meaningEs: string;
  whatToDoEs: string;
  shortHeroEs: string;
}

export const PASCAL_MOOD_ORDER: CompanionMood[] = ["calm", "attentive", "guardian"];

const MOOD_META: Record<CompanionMood, PascalMoodMeta> = {
  calm: {
    mood: "calm",
    src: "/pascal/pascal-welcome.jpg",
    alt: "Pascal Tranquilo: perro Fila Brasileiro negro con pañuelo verde salvia y expresión serena",
    ringClass: "ring-teal-300/90 bg-[#ECFDF5]",
    frameAnimClass: "pascal-frame-calm",
    imgAnimClass: "pascal-img-calm",
    svgStroke: "#14b8a6",
    radarBorderClass: "border-teal-400/60",
    badgeText: "Pascal · Tranquilo",
    shortLabel: "Tranquilo",
    trafficLabel: "Sin choques mayores",
    badgeClass: "bg-teal-50 text-teal-900 ring-teal-300",
    dotClass: "bg-teal-500",
    topAccentClass: "border-t-teal-500",
    activeBorderClass: "border-teal-400 ring-2 ring-teal-200/80 shadow-md",
    meaningEs:
      "Sin interacciones mayores, alergias ni duplicidades entre los medicamentos reconocidos.",
    whatToDoEs: "Sigue tu pauta y horarios del pastillero con calma.",
    shortHeroEs:
      "Todo luce compatible entre tus medicamentos: sigue los horarios sugeridos con tranquilidad.",
  },
  attentive: {
    mood: "attentive",
    src: "/pascal/pascal-attentive.jpg",
    alt: "Pascal Atento: perro Fila Brasileiro negro con pañuelo ámbar dorado inclinando la cabeza con curiosidad",
    ringClass: "ring-amber-400/90 bg-[#FFFBEB]",
    frameAnimClass: "pascal-frame-attentive",
    imgAnimClass: "pascal-img-attentive",
    svgStroke: "#f59e0b",
    radarBorderClass: "border-amber-400/70",
    badgeText: "Pascal · Atento",
    shortLabel: "Atento",
    trafficLabel: "Conviene ajustar o preguntar",
    badgeClass: "bg-amber-50 text-amber-950 ring-amber-300",
    dotClass: "bg-amber-500",
    topAccentClass: "border-t-amber-500",
    activeBorderClass: "border-amber-400 ring-2 ring-amber-200/80 shadow-md",
    meaningEs:
      "Hay un ajuste de horarios (ej. separar minerales), un cruce moderado o un plazo de uso a revisar.",
    whatToDoEs: "Respeta el pastillero y lleva las preguntas a tu control o farmacia.",
    shortHeroEs:
      "No es urgencia, pero conviene separar horarios o comentar un detalle en tu próximo control.",
  },
  guardian: {
    mood: "guardian",
    src: "/pascal/pascal-guardian.jpg",
    alt: "Pascal Guardián: perro Fila Brasileiro negro con pañuelo rojo borgoña y escudo dorado en postura protectora serena",
    ringClass: "ring-rose-400/90 bg-[#FFF1F2]",
    frameAnimClass: "pascal-frame-guardian",
    imgAnimClass: "pascal-img-guardian",
    svgStroke: "#e11d48",
    radarBorderClass: "border-rose-500/75",
    badgeText: "Pascal · Guardián",
    shortLabel: "Guardián",
    trafficLabel: "Confirmar hoy antes de seguir",
    badgeClass: "bg-rose-50 text-rose-950 ring-rose-300",
    dotClass: "bg-rose-600",
    topAccentClass: "border-t-rose-500",
    activeBorderClass: "border-rose-400 ring-2 ring-rose-200/80 shadow-md",
    meaningEs:
      "Detectó un cruce mayor, duplicidad oculta, alergia, alerta en embarazo/riñón o síntoma prioritario.",
    whatToDoEs:
      "Pausa lo nuevo o sin receta y confirma HOY (nunca suspendas crónicos clave de golpe).",
    shortHeroEs:
      "Alerta prioritaria para cuidarte: confirma hoy antes de la próxima toma sin cortar crónicos clave.",
  },
};

const SIZE_MAP = {
  xs: { px: 44, cls: "h-11 w-11", pad: "p-0.5", ringInset: "-inset-1" },
  sm: { px: 64, cls: "h-16 w-16", pad: "p-0.5", ringInset: "-inset-1.5" },
  md: { px: 96, cls: "h-22 w-22 sm:h-24 sm:w-24", pad: "p-1", ringInset: "-inset-2" },
  lg: { px: 124, cls: "h-26 w-26 sm:h-28 sm:w-28", pad: "p-1", ringInset: "-inset-2" },
};

interface PascalCompanionProps {
  mood?: CompanionMood;
  size?: "xs" | "sm" | "md" | "lg";
  animated?: boolean;
  showStatusEmblem?: boolean;
  className?: string;
}

export function PascalCompanion({
  mood = "calm",
  size = "md",
  animated = true,
  className = "",
}: PascalCompanionProps) {
  const meta = MOOD_META[mood];
  const dim = SIZE_MAP[size];

  return (
    <div
      key={mood}
      className={`relative inline-flex shrink-0 items-center justify-center ${
        animated ? "pascal-mood-enter" : ""
      }`}
    >
      {/* Guardian dual radar wave */}
      {animated && mood === "guardian" && (
        <>
          <span
            aria-hidden="true"
            className={`no-print pascal-radar-1 pointer-events-none absolute rounded-full border-2 ${dim.ringInset} ${meta.radarBorderClass}`}
          />
          <span
            aria-hidden="true"
            className={`no-print pascal-radar-2 pointer-events-none absolute rounded-full border-2 ${dim.ringInset} ${meta.radarBorderClass}`}
          />
        </>
      )}

      {/* Calm & Attentive animated SVG orbital arc */}
      {animated && mood !== "guardian" && (
        <svg
          aria-hidden="true"
          viewBox="0 0 120 120"
          className={`no-print pointer-events-none absolute ${dim.ringInset} ${
            mood === "attentive" ? "pascal-orbit-attentive" : "pascal-orbit-calm"
          }`}
        >
          <circle
            cx="60"
            cy="60"
            r="56"
            fill="none"
            stroke={meta.svgStroke}
            strokeWidth={size === "xs" ? "4" : "3"}
            strokeLinecap="round"
            strokeDasharray={mood === "attentive" ? "46 28 18 28" : "92 60 32 60"}
            opacity={mood === "attentive" ? "0.72" : "0.48"}
          />
        </svg>
      )}

      {/* Circular portrait medallion */}
      <div
        className={`relative shrink-0 overflow-hidden rounded-full ring-2 shadow-sm ${meta.ringClass} ${dim.cls} ${
          animated ? meta.frameAnimClass : ""
        } ${className}`}
      >
        <Image
          src={meta.src}
          alt={meta.alt}
          width={dim.px}
          height={dim.px}
          priority={size === "sm" || size === "lg"}
          className={`h-full w-full object-cover object-top ${animated ? meta.imgAnimClass : ""}`}
        />
      </div>
    </div>
  );
}

export function getPascalMoodMeta(mood: CompanionMood): PascalMoodMeta {
  return MOOD_META[mood];
}

export function PascalTrafficStepper({
  activeMood,
  onSelectMood,
}: {
  activeMood: CompanionMood;
  onSelectMood?: (mood: CompanionMood) => void;
}) {
  return (
    <div
      className="no-print inline-flex items-center gap-1 rounded-full border border-slate-200/90 bg-white/90 px-2 py-1 shadow-2xs"
      role="group"
      aria-label="Escala de niveles de Pascal"
    >
      {PASCAL_MOOD_ORDER.map((m, idx) => {
        const meta = MOOD_META[m];
        const active = activeMood === m;
        const Tag = onSelectMood ? "button" : "span";
        return (
          <div key={m} className="flex items-center gap-1">
            <Tag
              {...(onSelectMood
                ? {
                    type: "button" as const,
                    onClick: () => onSelectMood(m),
                    "aria-pressed": active,
                  }
                : {})}
              className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-semibold transition ${
                active
                  ? `${meta.badgeClass} font-bold ring-1`
                  : "text-slate-500"
              } ${onSelectMood ? "cursor-pointer hover:text-slate-900" : ""}`}
            >
              <span
                className={`h-2 w-2 rounded-full ${meta.dotClass} ${
                  active ? "pascal-badge-live" : "opacity-45"
                }`}
                aria-hidden="true"
              />
              <span>{meta.shortLabel}</span>
            </Tag>
            {idx < PASCAL_MOOD_ORDER.length - 1 && (
              <span className="h-px w-2.5 bg-slate-200" aria-hidden="true" />
            )}
          </div>
        );
      })}
    </div>
  );
}

interface PascalLevelsGuideProps {
  activeMood?: CompanionMood;
  compact?: boolean;
  onSelectMood?: (mood: CompanionMood) => void;
}

export function PascalLevelsGuide({
  activeMood,
  compact = false,
  onSelectMood,
}: PascalLevelsGuideProps) {
  return (
    <div
      className="grid gap-3 md:grid-cols-3"
      aria-label="Significado de los tres niveles de acompañamiento de Pascal"
    >
      {PASCAL_MOOD_ORDER.map((mood) => {
        const m = MOOD_META[mood];
        const isActive = activeMood === mood;
        const dimmed = Boolean(activeMood && !isActive);
        const interactive = Boolean(onSelectMood);
        const Wrapper = interactive ? "button" : "div";
        const LevelIcon =
          mood === "guardian" ? ShieldAlert : mood === "attentive" ? Eye : CheckCircle2;

        return (
          <Wrapper
            key={mood}
            {...(interactive
              ? {
                  type: "button" as const,
                  onClick: () => onSelectMood?.(mood),
                  "aria-pressed": isActive,
                }
              : {})}
            className={`group flex flex-col rounded-2xl border border-slate-200/90 border-t-[3px] bg-white p-4 text-left transition ${
              m.topAccentClass
            } ${
              isActive
                ? m.activeBorderClass
                : dimmed
                  ? "opacity-80 hover:border-slate-300 hover:opacity-100"
                  : "shadow-2xs hover:border-slate-300"
            } ${interactive ? "cursor-pointer" : ""}`}
          >
            <div className={`flex items-center gap-3.5 ${compact ? "" : "flex-col text-center"}`}>
              <PascalCompanion mood={mood} size={compact ? "sm" : "sm"} animated />
              <div className={compact ? "min-w-0 flex-1" : "space-y-1"}>
                <div
                  className={`flex flex-wrap items-center gap-1.5 ${
                    compact ? "" : "justify-center"
                  }`}
                >
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold ring-1 ${m.badgeClass}`}
                  >
                    <LevelIcon className="h-3 w-3" aria-hidden="true" />
                    {m.badgeText}
                  </span>
                  {isActive && (
                    <span className="rounded-full bg-slate-900 px-2 py-0.5 text-[10px] font-bold text-white">
                      Nivel actual
                    </span>
                  )}
                </div>
                <p className="text-xs font-bold text-slate-900">{m.trafficLabel}</p>
              </div>
            </div>

            <p
              className={`mt-2.5 text-xs leading-relaxed text-slate-600 ${
                compact ? "" : "text-center"
              }`}
            >
              {m.meaningEs}
            </p>

            {!compact && (
              <div className="mt-auto pt-3">
                <div className="flex items-start gap-1.5 rounded-xl bg-slate-50 px-3 py-2 text-[11px] leading-snug text-slate-800 ring-1 ring-slate-200/70">
                  <ArrowRight
                    className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700"
                    aria-hidden="true"
                  />
                  <span>
                    <strong className="text-slate-900">Qué hacer:</strong> {m.whatToDoEs}
                  </span>
                </div>
              </div>
            )}
          </Wrapper>
        );
      })}
    </div>
  );
}
