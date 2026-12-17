import fs from "node:fs";
import path from "node:path";
import { SITE_URL } from "@/lib/brand";

export { SITE_URL };

export type GuidelineSeoLang = "es" | "en" | "pt";

export interface SeoGuidelineExamItem {
  exam_id: string;
  short_code: string;
  title_patient: string;
  one_sentence: string;
  typical_timing: string;
}

export interface SeoGuidelineItem {
  guideline_id: string;
  slug: string;
  slug_es: string;
  slug_en: string;
  slug_pt: string;
  domain_code: string;
  domain_label: string;
  title: string;
  organization: string;
  evidence_year: number;
  last_clinical_review_iso: string;
  official_source_url: string;
  patient_plain_summary: string;
  patient_questions: string[];
  monitoring_anchors: string[];
  example_drugs: string[];
  total_linked_drugs: number;
  analyze_sample_meds: string;
  related_exams: SeoGuidelineExamItem[];
}

export interface SeoGuidelinesData {
  version: string;
  reviewed_iso: string;
  lang: GuidelineSeoLang;
  counts: {
    guidelines: number;
    labs: number;
    countries: number;
  };
  guidelines: SeoGuidelineItem[];
}

interface SeoGuidelinesCacheEntry {
  data: SeoGuidelinesData;
  bySlug: Map<string, SeoGuidelineItem>;
}

const _cache = new Map<GuidelineSeoLang, SeoGuidelinesCacheEntry>();

function resolveSeoGuidelinesPath(lang: GuidelineSeoLang): string {
  const fname = `seoGuidelines.${lang}.json`;
  const candidates = [
    path.join(process.cwd(), "src", "data", fname),
    path.join(process.cwd(), "frontend", "src", "data", fname),
    path.resolve(process.cwd(), "..", "src", "data", fname),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  throw new Error(`${fname} not found in candidates: ${candidates.join(", ")}`);
}

function loadSeoGuidelinesCache(lang: GuidelineSeoLang): SeoGuidelinesCacheEntry {
  const hit = _cache.get(lang);
  if (hit) return hit;
  const raw = fs.readFileSync(resolveSeoGuidelinesPath(lang), "utf8");
  const data = JSON.parse(raw) as SeoGuidelinesData;
  const bySlug = new Map<string, SeoGuidelineItem>(
    data.guidelines.map((item) => [item.slug, item]),
  );
  const entry: SeoGuidelinesCacheEntry = { data, bySlug };
  _cache.set(lang, entry);
  return entry;
}

export function getSeoGuidelines(lang: GuidelineSeoLang): SeoGuidelinesData {
  return loadSeoGuidelinesCache(lang).data;
}

export function getSeoGuidelineBySlug(
  lang: GuidelineSeoLang,
  slug: string,
): SeoGuidelineItem | undefined {
  return loadSeoGuidelinesCache(lang).bySlug.get(slug);
}

export function getGuidelineHref(lang: GuidelineSeoLang, slug?: string): string {
  const base =
    lang === "es" ? "/guias" : lang === "en" ? "/en/guidelines" : "/pt/diretrizes";
  return slug ? `${base}/${slug}` : base;
}

export function buildGuidelineLanguageAlternates(item?: SeoGuidelineItem) {
  const esPath = getGuidelineHref("es", item?.slug_es);
  const enPath = getGuidelineHref("en", item?.slug_en);
  const ptPath = getGuidelineHref("pt", item?.slug_pt);
  return {
    es: `${SITE_URL}${esPath}`,
    en: `${SITE_URL}${enPath}`,
    pt: `${SITE_URL}${ptPath}`,
    "x-default": `${SITE_URL}${esPath}`,
  };
}
