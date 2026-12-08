"use client";

import Image from "next/image";
import { CheckCircle2, Eye, ShieldAlert } from "lucide-react";
import type { CompanionMood } from "@/lib/types";

export interface PascalMoodMeta {
  mood: CompanionMood;
  src: string;
  alt: string;
  ringClass: string;
  frameAnimClass: string;
  imgAnimClass: string;
  badgeText: string;
  shortLabel: string;
  trafficLabel: string;
  badgeClass: string;
  dotClass: string;
  cardBorderActive: string;
  cardBg: string;
  meaningEs: string;
  whatToDoEs: string;
  examplesEs: string;
}

export const PASCAL_MOOD_ORDER: CompanionMood[] = ["calm", "attentive", "guardian"];

const MOOD_META: Record<CompanionMood, PascalMoodMeta> = {
  calm: {
    mood: "calm",
    src: "/pascal/pascal-welcome.jpg",
    alt: "Pascal, un perro Fila Brasileiro negro con pañuelo verde salvia acompañando tu consulta con calma",
    ringClass: "ring-teal-300 bg-[#F7F9F8]",
    frameAnimClass: "pascal-frame-calm",
    imgAnimClass: "pascal-img-calm",
    badgeText: "Pascal · Tranquilo",
    shortLabel: "Tranquilo",
    trafficLabel: "Nivel verde · Combinación esperada",
    badgeClass: "bg-teal-100 text-teal-950 ring-teal-300",
    dotClass: "bg-teal-500",
    cardBorderActive: "border-teal-500 ring-2 ring-teal-200",
    cardBg: "bg-teal-50/60 border-teal-200",
    meaningEs:
      "No se detectan choques mayores, alergias ni duplicidades peligrosas entre los medicamentos reconocidos.",
    whatToDoEs:
      "Sigue tu pauta habitual y los horarios del pastillero con tranquilidad (comidas, agua y controles rutinarios).",
    examplesEs:
      "Ej.: tratamientos crónicos compatibles o combinaciones habituales bien toleradas.",
  },
  attentive: {
    mood: "attentive",
    src: "/pascal/pascal-attentive.jpg",
    alt: "Pascal, un perro Fila Brasileiro negro inclinando la cabeza atento y amable sugiriendo revisar detalles con tu médico",
    ringClass: "ring-amber-400 bg-[#FDFBF7]",
    frameAnimClass: "pascal-frame-attentive",
    imgAnimClass: "pascal-img-attentive",
    badgeText: "Pascal · Atento",
    shortLabel: "Atento",
    trafficLabel: "Nivel ámbar · Conviene ajustar o consultar",
    badgeClass: "bg-amber-100 text-amber-950 ring-amber-300",
    dotClass: "bg-amber-500",
    cardBorderActive: "border-amber-500 ring-2 ring-amber-200",
    cardBg: "bg-amber-50/70 border-amber-200",
    meaningEs:
      "No hay una emergencia inmediata, pero sí un cruce moderado, una separación de horarios importante o un tiempo de uso que vale la pena revisar.",
    whatToDoEs:
      "Lleva las preguntas preparadas a tu próximo control o farmacia y respeta los horarios del pastillero.",
    examplesEs:
      "Ej.: separar levotiroxina del calcio/hierro, revisar uso prolongado de un IBP/ansiolítico o vigilar exámenes.",
  },
  guardian: {
    mood: "guardian",
    src: "/pascal/pascal-guardian.jpg",
    alt: "Pascal, un perro Fila Brasileiro negro en postura guardiana y serena cuidando tu seguridad",
    ringClass: "ring-rose-400 bg-[#F8F9FA]",
    frameAnimClass: "pascal-frame-guardian",
    imgAnimClass: "pascal-img-guardian",
    badgeText: "Pascal · Guardián",
    shortLabel: "Guardián",
    trafficLabel: "Nivel rojo · Confirmar hoy antes de seguir",
    badgeClass: "bg-rose-100 text-rose-950 ring-rose-300",
    dotClass: "bg-rose-600",
    cardBorderActive: "border-rose-500 ring-2 ring-rose-200",
    cardBg: "bg-rose-50/70 border-rose-200",
    meaningEs:
      "Detectó un riesgo prioritario: un cruce mayor, duplicidad oculta, alergia, alerta en embarazo/lactancia/riñón, un fármaco sin receta riesgoso o un síntoma de alarma.",
    whatToDoEs:
      "Haz una pausa en el medicamento nuevo o sin receta y confirma HOY con tu médico o farmacia. Nunca suspendas crónicos esenciales de golpe.",
    examplesEs:
      "Ej.: doble paracetamol o doble AINE oculto, alergia declarada, cruce mayor con anticoagulante o señal de urgencia.",
  },
};

const SIZE_MAP = {
  xs: { px: 40, cls: "h-10 w-10 rounded-full", iconWrap: "h-4 w-4 -bottom-0.5 -right-0.5", iconCls: "h-2.5 w-2.5" },
  sm: { px: 52, cls: "h-12 w-12 rounded-2xl", iconWrap: "h-5 w-5 -bottom-1 -right-1", iconCls: "h-3 w-3" },
  md: { px: 88, cls: "h-20 w-20 sm:h-24 sm:w-24 rounded-2xl", iconWrap: "h-6 w-6 -bottom-1 -right-1", iconCls: "h-3.5 w-3.5" },
  lg: { px: 120, cls: "h-24 w-24 sm:h-28 sm:w-28 rounded-3xl", iconWrap: "h-7 w-7 -bottom-1.5 -right-1.5", iconCls: "h-4 w-4" },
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
  showStatusEmblem = true,
  className = "",
}: PascalCompanionProps) {
  const meta = MOOD_META[mood];
  const dim = SIZE_MAP[size];

  const emblemStyle =
    mood === "guardian"
      ? "bg-rose-600 text-white ring-2 ring-white"
      : mood === "attentive"
        ? "bg-amber-500 text-white ring-2 ring-white"
        : "bg-teal-600 text-white ring-2 ring-white";

  const EmblemIcon =
    mood === "guardian" ? ShieldAlert : mood === "attentive" ? Eye : CheckCircle2;

  return (
    <div key={mood} className={`relative inline-flex shrink-0 ${animated ? "pascal-mood-enter" : ""}`}>
      <div
        className={`relative shrink-0 overflow-hidden ring-2 shadow-sm ${meta.ringClass} ${dim.cls} ${
          animated ? meta.frameAnimClass : ""
        } ${className}`}
      >
        <Image
          src={meta.src}
          alt={meta.alt}
          width={dim.px}
          height={dim.px}
          priority={size === "sm" || size === "lg"}
          className={`h-full w-full object-cover ${animated ? meta.imgAnimClass : ""}`}
        />
      </div>
      {showStatusEmblem && (
        <span
          aria-hidden="true"
          title={meta.badgeText}
          className={`no-print absolute flex items-center justify-center rounded-full shadow-sm ${dim.iconWrap} ${emblemStyle} ${
            animated && mood !== "calm" ? "pascal-badge-live" : ""
          }`}
        >
          <EmblemIcon className={dim.iconCls} />
        </span>
      )}
    </div>
  );
}

export function getPascalMoodMeta(mood: CompanionMood): PascalMoodMeta {
  return MOOD_META[mood];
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
      className={`grid gap-2.5 ${compact ? "sm:grid-cols-3" : "md:grid-cols-3"}`}
      aria-label="Significado de los tres niveles de acompañamiento de Pascal"
    >
      {PASCAL_MOOD_ORDER.map((mood) => {
        const m = MOOD_META[mood];
        const isActive = activeMood === mood;
        const interactive = Boolean(onSelectMood);
        const Wrapper = interactive ? "button" : "div";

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
            className={`flex flex-col rounded-2xl border p-3 text-left transition ${m.cardBg} ${
              isActive ? m.cardBorderActive : "hover:border-slate-300"
            } ${interactive ? "cursor-pointer" : ""}`}
          >
            <div className="flex items-center gap-3">
              <PascalCompanion mood={mood} size={compact ? "sm" : "sm"} animated showStatusEmblem />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-bold ring-1 ${m.badgeClass}`}
                  >
                    <span className={`h-1.5 w-1.5 rounded-full ${m.dotClass}`} aria-hidden="true" />
                    {m.badgeText}
                  </span>
                  {isActive && (
                    <span className="rounded-full bg-slate-900 px-2 py-0.5 text-[10px] font-bold text-white">
                      Nivel actual
                    </span>
                  )}
                </div>
                <p className="mt-1 text-[11px] font-semibold text-slate-800">{m.trafficLabel}</p>
              </div>
            </div>

            <p className="mt-2 text-xs leading-relaxed text-slate-800">{m.meaningEs}</p>

            {!compact && (
              <>
                <p className="mt-1.5 rounded-xl bg-white/80 px-2.5 py-1.5 text-[11px] leading-relaxed text-slate-800 ring-1 ring-slate-200/70">
                  <strong className="text-slate-900">Qué hacer: </strong>
                  {m.whatToDoEs}
                </p>
                <p className="mt-1.5 text-[10.5px] leading-snug text-slate-600">{m.examplesEs}</p>
              </>
            )}
          </Wrapper>
        );
      })}
    </div>
  );
}
