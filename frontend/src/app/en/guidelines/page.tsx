import type { Metadata } from "next";
import { GuidelineSeoIndexView } from "@/components/GuidelineSeoIndexView";
import {
  buildGuidelineLanguageAlternates,
  getSeoGuidelines,
  SITE_URL,
} from "@/lib/seoGuidelines";

export const revalidate = false;

export const metadata: Metadata = {
  title: "32 Global Clinical Guidelines & 34-Country Reference | Concomitant Pascal",
  description:
    "Browse 32 international clinical guidelines (ESC, ADA, KDIGO, GINA, GOLD, CANMAT, NICE, IASP, EULAR, ECCO, WHO, ESMO, AAD, EGS) with 29 dual-lens labs and 34-country alignment.",
  alternates: {
    canonical: `${SITE_URL}/en/guidelines`,
    languages: buildGuidelineLanguageAlternates(),
  },
  openGraph: {
    title: "32 Global Clinical Guidelines | Concomitant Pascal",
    description:
      "Plain-language patient education, linked lab checks, and 34-country regulatory alignment.",
    url: `${SITE_URL}/en/guidelines`,
    type: "website",
    locale: "en_US",
  },
};

export default function GuidelinesEnIndexPage() {
  const catalog = getSeoGuidelines("en");
  return <GuidelineSeoIndexView lang="en" catalog={catalog} />;
}
