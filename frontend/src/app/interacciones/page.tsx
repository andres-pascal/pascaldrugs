import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, ShieldAlert, Sparkles } from "lucide-react";
import { CATALOG_METRICS, SITE_URL } from "@/lib/brand";
import { getSeoCatalog } from "@/lib/seoCatalog";
import { SeoDirectoryExplorer, type DirectoryCardItem, type DirectoryGroup } from "@/components/SeoDirectoryExplorer";

export const metadata: Metadata = {
  title: "Guía de Interacciones de Medicamentos Frecuentes (España y LATAM)",
  description: `Consulta gratis ${CATALOG_METRICS.ddis} interacciones medicamentosas curadas de alto impacto clínico en español: explicación clara para pacientes, detalle profesional, signos de alerta y alternativas terapéuticas.`,
  alternates: {
    canonical: "/interacciones",
  },
  openGraph: {
    title: "Guía de Interacciones de Medicamentos · Concomitant Pascal",
    description: `Explora ${CATALOG_METRICS.ddis} interacciones curadas y revisa tu esquema completo gratis y sin registro (0 % PHI).`,
    url: `${SITE_URL}/interacciones`,
  },
};

function normForSearch(s: string): string {
  return s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

export default function InteraccionesIndexPage() {
  const seoCatalog = getSeoCatalog();
  const groups: DirectoryGroup[] = [
    {
      key: "major",
      label: "Prioridad alta (Evitar o confirmar antes de la siguiente dosis)",
      description:
        "Combinaciones con contraindicación, pérdida grave de eficacia o riesgo serio de sangrado, arritmia, daño renal/hepático o toxicidad.",
    },
    {
      key: "moderate",
      label: "Vigilancia, ajuste de dosis o separación de horarios",
      description:
        "Combinaciones manejables mediante separación en el pastillero, control analítico o ajuste médico supervisado.",
    },
  ];

  const items: DirectoryCardItem[] = seoCatalog.interactions.map((item) => ({
    slug: item.slug,
    href: `/interacciones/${item.slug}`,
    title: `${item.drug_a_es} + ${item.drug_b_es}`,
    subtitle: item.patient_title_es || item.title_es,
    badge: item.severity === "major" ? "Prioridad alta" : "Vigilancia / ajuste",
    badgeTone: item.severity === "major" ? "rose" : "amber",
    groupKey: item.severity === "major" ? "major" : "moderate",
    searchHaystack: normForSearch(
      `${item.drug_a_es} ${item.drug_b_es} ${item.drug_a_en} ${item.drug_b_en} ${item.drug_a_brands.join(" ")} ${item.drug_b_brands.join(" ")} ${item.title_es} ${item.patient_title_es}`,
    ),
  }));

  return (
    <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-800 hover:text-teal-950"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Volver al analizador Pascal
        </Link>
        <Link
          href="/combinaciones"
          className="text-sm font-semibold text-indigo-800 underline hover:text-indigo-950"
        >
          Ver {seoCatalog.counts.combos} combinaciones en 1 pastilla (FDC) →
        </Link>
      </div>

      <header className="mb-8 rounded-2xl border border-teal-200/80 bg-white p-6 shadow-xs sm:p-8">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-teal-50 px-3 py-1 text-xs font-bold text-teal-900 ring-1 ring-teal-200">
          <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
          Cubo Clínico Curado · {seoCatalog.counts.interactions} pares de alto impacto · Revisión {seoCatalog.reviewed_iso}
        </div>
        <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
          Guía de Interacciones de Medicamentos en Español
        </h1>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-700">
          Cada ficha responde con lenguaje claro para pacientes, cuidadores y profesionales si dos medicamentos pueden
          tomarse juntos, si separar horarios resuelve el cruce y qué alternativas comentar con el médico o químico
          farmacéutico. Además, en el analizador principal puedes cruzar hasta 18 medicamentos contra <strong>reglas curadas FDA / AEMPS / EMA, fichas técnicas OpenFDA SPL</strong> y farmacogenómica poblacional (CPIC CC0).
        </p>
        <div className="mt-4">
          <Link
            href="/"
            className="inline-flex items-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-teal-900"
          >
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            Revisar mi lista completa de medicamentos gratis
          </Link>
        </div>
      </header>

      <SeoDirectoryExplorer
        placeholder="Filtrar por principio activo o marca (ej. clopidogrel, omeprazol, ibuprofeno, sintrom, amiodarona, rilpivirina)..."
        items={items}
        groups={groups}
      />
    </main>
  );
}
