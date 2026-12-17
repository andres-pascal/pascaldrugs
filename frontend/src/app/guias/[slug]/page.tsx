import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { GuidelineSeoDetailView } from "@/components/GuidelineSeoDetailView";
import {
  buildGuidelineLanguageAlternates,
  getGuidelineHref,
  getSeoGuidelineBySlug,
  getSeoGuidelines,
  SITE_URL,
} from "@/lib/seoGuidelines";

export const dynamicParams = false;
export const revalidate = false;

export function generateStaticParams() {
  return getSeoGuidelines("es").guidelines.map((g) => ({ slug: g.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const item = getSeoGuidelineBySlug("es", slug);
  if (!item) return {};

  const title = `${item.title} (${item.organization}) | Concomitant Pascal`;
  const description = item.patient_plain_summary.slice(0, 160);
  const canonicalPath = getGuidelineHref("es", item.slug);

  return {
    title,
    description,
    alternates: {
      canonical: `${SITE_URL}${canonicalPath}`,
      languages: buildGuidelineLanguageAlternates(item),
    },
    openGraph: {
      title,
      description,
      url: `${SITE_URL}${canonicalPath}`,
      type: "article",
      locale: "es_ES",
    },
  };
}

export default async function GuidelineEsDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const item = getSeoGuidelineBySlug("es", slug);
  if (!item) notFound();
  const catalog = getSeoGuidelines("es");
  return <GuidelineSeoDetailView lang="es" item={item} catalog={catalog} />;
}
