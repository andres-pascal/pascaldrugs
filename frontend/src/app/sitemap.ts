import type { MetadataRoute } from "next";
import { getSeoCatalog, SITE_URL } from "@/lib/seoCatalog";

export default function sitemap(): MetadataRoute.Sitemap {
  const seoCatalog = getSeoCatalog();
  const lastMod = new Date(`${seoCatalog.reviewed_iso}T00:00:00.000Z`);

  const corePages: MetadataRoute.Sitemap = [
    {
      url: `${SITE_URL}/`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 1.0,
    },
    {
      url: `${SITE_URL}/guias`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.95,
    },
    {
      url: `${SITE_URL}/vacunas`,
      lastModified: lastMod,
      changeFrequency: "weekly",
      priority: 0.95,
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
  ];

  const toLastMod = (iso?: string): Date =>
    iso ? new Date(`${iso}T00:00:00.000Z`) : lastMod;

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

  return [...corePages, ...interactionPages, ...comboPages];
}
