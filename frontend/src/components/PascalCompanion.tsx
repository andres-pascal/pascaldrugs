"use client";

import Image from "next/image";
import type { CompanionMood } from "@/lib/types";

interface PascalCompanionProps {
  mood?: CompanionMood;
  size?: "sm" | "md" | "lg";
  className?: string;
}

const MOOD_META: Record<
  CompanionMood,
  { src: string; alt: string; ringClass: string; badgeText: string; badgeClass: string }
> = {
  calm: {
    src: "/pascal/pascal-welcome.jpg",
    alt: "Pascal, un perro Fila Brasileiro negro con pañuelo verde salvia acompañando tu consulta con calma",
    ringClass: "ring-teal-200 bg-[#F7F9F8]",
    badgeText: "Pascal · Tranquilo",
    badgeClass: "bg-teal-100 text-teal-950 ring-teal-300",
  },
  attentive: {
    src: "/pascal/pascal-attentive.jpg",
    alt: "Pascal, un perro Fila Brasileiro negro atento y amable sugiriendo conversar detalles con tu médico",
    ringClass: "ring-amber-300 bg-[#FDFBF7]",
    badgeText: "Pascal · Atento",
    badgeClass: "bg-amber-100 text-amber-950 ring-amber-300",
  },
  guardian: {
    src: "/pascal/pascal-guardian.jpg",
    alt: "Pascal, un perro Fila Brasileiro negro en postura guardiana y serena cuidando tu seguridad",
    ringClass: "ring-rose-300 bg-[#F8F9FA]",
    badgeText: "Pascal · Guardián",
    badgeClass: "bg-rose-100 text-rose-950 ring-rose-300",
  },
};

const SIZE_MAP = {
  sm: { px: 44, cls: "h-11 w-11 rounded-full" },
  md: { px: 88, cls: "h-20 w-20 sm:h-24 sm:w-24 rounded-2xl" },
  lg: { px: 120, cls: "h-24 w-24 sm:h-28 sm:w-28 rounded-3xl" },
};

export function PascalCompanion({
  mood = "calm",
  size = "md",
  className = "",
}: PascalCompanionProps) {
  const meta = MOOD_META[mood];
  const dim = SIZE_MAP[size];

  return (
    <div
      className={`relative shrink-0 overflow-hidden ring-2 shadow-sm ${meta.ringClass} ${dim.cls} ${className}`}
    >
      <Image
        src={meta.src}
        alt={meta.alt}
        width={dim.px}
        height={dim.px}
        priority={size === "sm" || size === "lg"}
        className="h-full w-full object-cover"
      />
    </div>
  );
}

export function getPascalMoodMeta(mood: CompanionMood) {
  return MOOD_META[mood];
}
