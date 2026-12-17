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
  return getSeoGuidelines("en").guidelines.map((g) => ({ slug: g.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const item = getSeoGuidelineBySlug("en", slug);
  if (!item) return {};

  const title = `${item.title} (${item.organization}) | Concomitant Pascal`;
  const description = item.patient_plain_summary.slice(0, 160);
  const canonicalPath = getGuidelineHref("en", item.slug);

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
      locale: "en_US",
    },
  };
}

export default async function GuidelineEnDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const item = getSeoGuidelineBySlug("en", slug);
  if (!item) notFound();
  const catalog = getSeoGuidelines("en");
  return <GuidelineSeoDetailView lang="en" item={item} catalog={catalog} />;
}
