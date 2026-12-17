import fs from "node:fs";
import path from "node:path";
import { SITE_URL } from "@/lib/brand";

export { SITE_URL };

export interface SeoInteractionItem {
  slug: string;
  drug_a_en: string;
  drug_b_en: string;
  drug_a_es: string;
  drug_b_es: string;
  drug_a_brands: string[];
  drug_b_brands: string[];
  severity: "major" | "moderate" | "minor" | string;
  mechanism_type: string;
  shared_pathways: string[];
  title_es: string;
  patient_title_es: string;
  patient_summary_es: string;
  clinical_detail_es: string;
  red_flag_symptoms_es: string[];
  management_es: string;
  alternative_discussion_es: string;
  source: string;
  spacing_solvable: boolean;
  resolution_owner: string;
  reviewed_iso?: string;
  analyze_meds: string;
  related_combo_slugs: string[];
  related_interaction_slugs: string[];
}

export interface SeoComboIngredient {
  inn_en: string;
  inn_es: string;
  class_es: string;
  patient_role_es: string;
  food_label_es: string;
  swallowing_note_es: string;
  tips_es: string[];
  red_flags_es: string[];
  pgx_genes: string[];
}

export interface SeoComboItem {
  slug: string;
  brand_display: string;
  short_name: string;
  aliases: string[];
  category: "vih_prep" | "infecciones_tb_vhc" | "cardio_diabetes" | "dolor_resp_neuro" | "otros" | string;
  note_es: string;
  ingredients: SeoComboIngredient[];
  related_interaction_slugs: string[];
  reviewed_iso?: string;
  analyze_med: string;
}

export interface SeoCatalogData {
  version: string;
  reviewed_iso: string;
  counts: {
    inns: number;
    combos: number;
    interactions: number;
    pgx_genes: number;
  };
  interactions: SeoInteractionItem[];
  combos: SeoComboItem[];
}

interface SeoCatalogCache {
  data: SeoCatalogData;
  interactionBySlug: Map<string, SeoInteractionItem>;
  comboBySlug: Map<string, SeoComboItem>;
}

let _cache: SeoCatalogCache | null = null;

function resolveSeoCatalogPath(): string {
  const candidates = [
    path.join(process.cwd(), "src", "data", "seoCatalog.json"),
    path.join(process.cwd(), "frontend", "src", "data", "seoCatalog.json"),
    path.resolve(process.cwd(), "..", "src", "data", "seoCatalog.json"),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  throw new Error(`seoCatalog.json not found in candidates: ${candidates.join(", ")}`);
}

function loadSeoCatalogCache(): SeoCatalogCache {
  if (_cache) return _cache;
  const raw = fs.readFileSync(resolveSeoCatalogPath(), "utf8");
  const data = JSON.parse(raw) as SeoCatalogData;
  const interactionBySlug = new Map<string, SeoInteractionItem>(
    data.interactions.map((item) => [item.slug, item]),
  );
  const comboBySlug = new Map<string, SeoComboItem>(
    data.combos.map((item) => [item.slug, item]),
  );
  _cache = { data, interactionBySlug, comboBySlug };
  return _cache;
}

/** Lazy server-only singleton loader: keeps 1.2 MB+ SEO JSON out of Webpack server bundles & low-RAM idle memory. */
export function getSeoCatalog(): SeoCatalogData {
  return loadSeoCatalogCache().data;
}

export function getInteractionBySlug(slug: string): SeoInteractionItem | undefined {
  return loadSeoCatalogCache().interactionBySlug.get(slug);
}

export function getComboBySlug(slug: string): SeoComboItem | undefined {
  return loadSeoCatalogCache().comboBySlug.get(slug);
}

/** Top-N interactions to pre-render at build time; all remaining slugs render on-demand via ISR (`dynamicParams = true`). */
export function getTopStaticInteractionSlugs(limit = 200): Array<{ slug: string }> {
  const { interactions } = getSeoCatalog();
  const sorted = [...interactions].sort((a, b) => {
    const sevA = a.severity === "major" ? 0 : 1;
    const sevB = b.severity === "major" ? 0 : 1;
    if (sevA !== sevB) return sevA - sevB;
    return a.slug.localeCompare(b.slug);
  });
  return sorted.slice(0, limit).map((item) => ({ slug: item.slug }));
}

/** Top-N FDC combinations to pre-render at build time; remaining FDCs render on-demand via ISR. */
export function getTopStaticComboSlugs(limit = 80): Array<{ slug: string }> {
  const { combos } = getSeoCatalog();
  const catPriority: Record<string, number> = {
    vih_prep: 0,
    infecciones_tb_vhc: 1,
    cardio_diabetes: 2,
    dolor_resp_neuro: 3,
    otros: 4,
  };
  const sorted = [...combos].sort((a, b) => {
    const pA = catPriority[a.category] ?? 9;
    const pB = catPriority[b.category] ?? 9;
    if (pA !== pB) return pA - pB;
    return a.slug.localeCompare(b.slug);
  });
  return sorted.slice(0, limit).map((combo) => ({ slug: combo.slug }));
}

export const COMBO_CATEGORY_META: Record<string, { label: string; description: string }> = {
  vih_prep: {
    label: "VIH y PrEP (Antirretrovirales combinados)",
    description:
      "Comprimidos únicos y combinaciones fijas de antirretrovirales con alertas críticas de CYP3A4, cationes (calcio/hierro/antiácidos), IBP y función renal.",
  },
  infecciones_tb_vhc: {
    label: "H. pylori, Tuberculosis, Hepatitis C e Infecciones",
    description:
      "Packs y combinaciones fijas antimicrobianas y antivirales (Pylera, RHZE, Epclusa, Maviret, Talicia, Augmentine, Bactrim).",
  },
  cardio_diabetes: {
    label: "Cardiovascular, Hipertensión, Colesterol y Diabetes",
    description:
      "Polipíldoras antihipertensivas, hipolipemiantes y antidiabéticas duales o triples con prevención de duplicidades y Triple Whammy renal.",
  },
  dolor_resp_neuro: {
    label: "Dolor, Migraña, Respiratorio (Inhaladores) y Neurología",
    description:
      "Analgésicos compuestos, relajantes musculares, inhaladores dobles/triples y antiparkinsonianos con vigilancia de opioides, AINEs y carga anticolinérgica.",
  },
  otros: {
    label: "Antigripales, Urología, Control de Peso y Otros",
    description:
      "Combinaciones frecuentes de farmacia y especialidad (Tapsin, Frenadol, Mysimba, Combodart, Cariban, Symbyax y más).",
  },
};
