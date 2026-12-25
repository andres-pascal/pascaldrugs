import type { EvidencePyramidLevel } from "./types";

export const GRAPH_TUTORIAL_STORAGE_KEY = "pascal_graph_tutorial_seen_v1";

export interface BapPyramidTierMeta {
  level: EvidencePyramidLevel;
  rank: 1 | 2 | 3 | 4;
  roman: "I" | "II" | "III" | "IV";
  shortTitleEs: string;
  fullTitleEs: string;
  weightBandEs: string;
  ebmParallelEs: string;
  clinicalMeaningEs: string;
  widthClass: string;
  pillClass: string;
  barClass: string;
}

export const BAP_PYRAMID_TIERS: readonly BapPyramidTierMeta[] = [
  {
    level: "nivel_1_mbe_direct",
    rank: 1,
    roman: "I",
    shortTitleEs: "Nivel I · MBE directa",
    fullTitleEs: "Nivel I · Cúspide MBE directa",
    weightBandEs: "Peso epistémico máximo",
    ebmParallelEs: "Paralelo MBE: Guías clínicas y ensayos directos (E1) con simulación limpia",
    clinicalMeaningEs:
      "Sustitución o separación horaria directa respaldada por guía clínica, sin nuevos choques PK/PD ni sobrecarga orgánica.",
    widthClass: "w-[58%] sm:w-[54%]",
    pillClass: "bg-emerald-100 text-emerald-950 ring-emerald-400",
    barClass: "border-emerald-400 bg-emerald-50 text-emerald-950",
  },
  {
    level: "nivel_2_protocol_pgx",
    rank: 2,
    roman: "II",
    shortTitleEs: "Nivel II · Protocolo / PGx",
    fullTitleEs: "Nivel II · Protocolo MBE / PGx / Formulación",
    weightBandEs: "Peso epistémico alto",
    ebmParallelEs: "Paralelo MBE: Protocolos CPIC, cambio de formulación (EC-MPS), deprescripción MBE o habilitador",
    clinicalMeaningEs:
      "Intervención protocolizada (PGx CPIC, ajuste de dosis/estrato, habilitador como Patiromer/Tiamina o deprescripción de guía).",
    widthClass: "w-[74%] sm:w-[70%]",
    pillClass: "bg-teal-100 text-teal-950 ring-teal-400",
    barClass: "border-teal-400 bg-teal-50 text-teal-950",
  },
  {
    level: "nivel_3_mechanistic_bridge",
    rank: 3,
    roman: "III",
    shortTitleEs: "Nivel III · Puente mecanístico",
    fullTitleEs: "Nivel III · Puente mecanístico / Familia validada",
    weightBandEs: "Peso epistémico moderado",
    ebmParallelEs: "Paralelo MBE: Equivalencia funcional validada por diana/mecanismo (E2) × disponibilidad local",
    clinicalMeaningEs:
      "Alternativa por conservación de familia o diana cuando las líneas directas están bloqueadas o sin stock local; verificar ficha técnica.",
    widthClass: "w-[88%] sm:w-[86%]",
    pillClass: "bg-sky-100 text-sky-950 ring-sky-400",
    barClass: "border-sky-400 bg-sky-50 text-sky-950",
  },
  {
    level: "nivel_4_exploratory_anchor",
    rank: 4,
    roman: "IV",
    shortTitleEs: "Nivel IV · Vigilancia ancla",
    fullTitleEs: "Nivel IV · Vigilancia de ancla / Orientativo",
    weightBandEs: "Peso epistémico base",
    ebmParallelEs: "Paralelo MBE: Fármaco ancla protegido bajo monitoreo con umbrales (Peldaño 5 / MUS) o perfil E3",
    clinicalMeaningEs:
      "Terapia crítica que no debe suspenderse a ciegas: se documenta vigilancia clínica/paraclínica con umbrales o perfil orientativo.",
    widthClass: "w-full",
    pillClass: "bg-amber-100 text-amber-950 ring-amber-400",
    barClass: "border-amber-400 bg-amber-50 text-amber-950",
  },
] as const;

const TIER_BY_LEVEL: Record<EvidencePyramidLevel, BapPyramidTierMeta> = {
  nivel_1_mbe_direct: BAP_PYRAMID_TIERS[0],
  nivel_2_protocol_pgx: BAP_PYRAMID_TIERS[1],
  nivel_3_mechanistic_bridge: BAP_PYRAMID_TIERS[2],
  nivel_4_exploratory_anchor: BAP_PYRAMID_TIERS[3],
};

export function getBapPyramidTierMeta(level?: EvidencePyramidLevel | null): BapPyramidTierMeta {
  if (level && level in TIER_BY_LEVEL) {
    return TIER_BY_LEVEL[level];
  }
  return TIER_BY_LEVEL.nivel_2_protocol_pgx;
}

export function hasSeenGraphTutorial(): boolean {
  if (typeof window === "undefined") return true;
  try {
    return window.localStorage.getItem(GRAPH_TUTORIAL_STORAGE_KEY) === "1";
  } catch {
    return true;
  }
}

export function markGraphTutorialSeen(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(GRAPH_TUTORIAL_STORAGE_KEY, "1");
  } catch {
    // Ignore storage quota or private-mode restrictions
  }
}

export function resetGraphTutorialSeen(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(GRAPH_TUTORIAL_STORAGE_KEY);
  } catch {
    // Ignore storage restrictions
  }
}
