import type { MetadataRoute } from "next";
import { getSeoCatalog, SITE_URL } from "@/lib/seoCatalog";
import {
  buildGuidelineLanguageAlternates,
  getGuidelineHref,
  getSeoGuidelines,
} from "@/lib/seoGuidelines";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  const seoCatalog = getSeoCatalog();
  const esGuidelines = getSeoGuidelines("es");
  const enGuidelines = getSeoGuidelines("en");
  const ptGuidelines = getSeoGuidelines("pt");
  const lastMod = new Date(`${seoCatalog.reviewed_iso}T00:00:00.000Z`);

  const toLastMod = (iso?: string): Date =>
    iso ? new Date(`${iso}T00:00:00.000Z`) : lastMod;

  const indexAlternates = { languages: buildGuidelineLanguageAlternates() };

  const corePages: MetadataRoute.Sitemap = [
    {
      url: `${SITE_URL}/`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 1.0,
    },
    {
      url: `${SITE_URL}/rapido`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.98,
    },
    {
      url: `${SITE_URL}/guias`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.95,
      alternates: indexAlternates,
    },
    {
      url: `${SITE_URL}/en/guidelines`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.95,
      alternates: indexAlternates,
    },
    {
      url: `${SITE_URL}/pt/diretrizes`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.95,
      alternates: indexAlternates,
    },
    {
      url: `${SITE_URL}/vacunas`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.95,
    },
    {
      url: `${SITE_URL}/grafo`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.85,
    },
    {
      url: `${SITE_URL}/interacciones`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.9,
    },
    {
      url: `${SITE_URL}/combinaciones`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.9,
    },
    {
      url: `${SITE_URL}/profesionales`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.85,
    },
    {
      url: `${SITE_URL}/aviso-clinico`,
      lastModified: lastMod,
      changeFrequency: "monthly",
      priority: 0.5,
    },
    {
      url: `${SITE_URL}/privacidad`,
      lastModified: lastMod,
      changeFrequency: "monthly",
      priority: 0.4,
    },
    {
      url: `${SITE_URL}/terminos`,
      lastModified: lastMod,
      changeFrequency: "monthly",
      priority: 0.4,
    },
  ];

  const guidelinePages: MetadataRoute.Sitemap = [
    ...esGuidelines.guidelines.map((g) => ({
      url: `${SITE_URL}${getGuidelineHref("es", g.slug)}`,
      lastModified: toLastMod(g.last_clinical_review_iso),
      changeFrequency: "monthly" as const,
      priority: 0.9,
      alternates: { languages: buildGuidelineLanguageAlternates(g) },
    })),
    ...enGuidelines.guidelines.map((g) => ({
      url: `${SITE_URL}${getGuidelineHref("en", g.slug)}`,
      lastModified: toLastMod(g.last_clinical_review_iso),
      changeFrequency: "monthly" as const,
      priority: 0.88,
      alternates: { languages: buildGuidelineLanguageAlternates(g) },
    })),
    ...ptGuidelines.guidelines.map((g) => ({
      url: `${SITE_URL}${getGuidelineHref("pt", g.slug)}`,
      lastModified: toLastMod(g.last_clinical_review_iso),
      changeFrequency: "monthly" as const,
      priority: 0.88,
      alternates: { languages: buildGuidelineLanguageAlternates(g) },
    })),
  ];

  const interactionPages: MetadataRoute.Sitemap = seoCatalog.interactions.map((item) => ({
    url: `${SITE_URL}/interacciones/${item.slug}`,
    lastModified: toLastMod(item.reviewed_iso),
    changeFrequency: "monthly",
    priority: item.severity === "major" ? 0.85 : 0.75,
  }));

  const comboPages: MetadataRoute.Sitemap = seoCatalog.combos.map((combo) => ({
    url: `${SITE_URL}/combinaciones/${combo.slug}`,
    lastModified: toLastMod(combo.reviewed_iso),
    changeFrequency: "monthly",
    priority: 0.8,
  }));

  return [...corePages, ...guidelinePages, ...interactionPages, ...comboPages];
}
