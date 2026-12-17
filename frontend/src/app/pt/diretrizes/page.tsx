import type { Metadata } from "next";
import { GuidelineSeoIndexView } from "@/components/GuidelineSeoIndexView";
import {
  buildGuidelineLanguageAlternates,
  getSeoGuidelines,
  SITE_URL,
} from "@/lib/seoGuidelines";

export const revalidate = false;

export const metadata: Metadata = {
  title: "32 Diretrizes Clínicas Internacionais e 34 Países | Concomitant Pascal",
  description:
    "Explore 32 diretrizes clínicas internacionais (ESC, ADA, KDIGO, GINA, GOLD, CANMAT, NICE, IASP, EULAR, ECCO, OMS, ESMO, AAD, EGS) com 29 exames Dual-Lens e alinhamento em 34 países.",
  alternates: {
    canonical: `${SITE_URL}/pt/diretrizes`,
    languages: buildGuidelineLanguageAlternates(),
  },
  openGraph: {
    title: "32 Diretrizes Clínicas Internacionais | Concomitant Pascal",
    description:
      "Referência educativa clara para pacientes, exames vinculados e protocolos em 34 países.",
    url: `${SITE_URL}/pt/diretrizes`,
    type: "website",
    locale: "pt_BR",
  },
};

export default function GuidelinesPtIndexPage() {
  const catalog = getSeoGuidelines("pt");
  return <GuidelineSeoIndexView lang="pt" catalog={catalog} />;
}
