import rawCatalog from "@/data/seoCatalog.json";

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

export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://drugsconcomitant.com").replace(/\/+$/, "");

export const seoCatalog = rawCatalog as SeoCatalogData;

const interactionBySlug = new Map<string, SeoInteractionItem>(
  seoCatalog.interactions.map((item) => [item.slug, item]),
);

const comboBySlug = new Map<string, SeoComboItem>(
  seoCatalog.combos.map((item) => [item.slug, item]),
);

export function getInteractionBySlug(slug: string): SeoInteractionItem | undefined {
  return interactionBySlug.get(slug);
}

export function getComboBySlug(slug: string): SeoComboItem | undefined {
  return comboBySlug.get(slug);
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
